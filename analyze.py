"""Analyse Fitts's Law data. Usage:
    python analyze.py                # analyse all CSVs in data/
    python analyze.py --simulate     # write FAKE data to data/sim_*.csv to test the pipeline
Never report simulated data as results.
"""
import argparse, glob, os
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
from scipy import stats

def simulate(n_participants=4):
    rng = np.random.default_rng(0)
    for dev, (a, b) in {"mouse": (150, 130), "touchpad": (300, 220)}.items():
        for p in range(n_participants):
            rows = []
            for blk, (W, D) in enumerate([(w, d) for w in (16, 32, 64) for d in (128, 256, 512)], 1):
                ID = np.log2(D / W + 1)
                for t in range(1, 11):
                    mt = a + b * ID + rng.normal(0, 40)
                    dx = rng.normal(0, W / 4.133 * 1.1)
                    rows.append(dict(participant=f"sim{p}", device=dev, block=blk, trial=t, W=W, D=D,
                                     ID=ID, hit=int(abs(dx) <= W / 2), dx=dx, mt_ms=mt))
            pd.DataFrame(rows).to_csv(f"data/sim_{dev}_{p}.csv", index=False)

def load():
    files = sorted(glob.glob("data/*.csv"))
    if not files: raise SystemExit("No CSVs in data/. Run the experiment or use --simulate.")
    return pd.concat([pd.read_csv(f) for f in files], ignore_index=True)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--simulate", action="store_true")
    ap.add_argument("--max-err", type=float, default=0.25, help="drop blocks with a higher miss rate (default 0.25)")
    ap.add_argument("--max-mt", type=float, default=5000, help="drop movement times above this many ms (default 5000)")
    args = ap.parse_args()
    if args.simulate:
        os.makedirs("data", exist_ok=True); simulate()
    df = load()
    if "attempt" in df: df["attempt"] = df["attempt"].fillna(1)      # files without an attempt column count as attempt 1
    # Only the devices offered by the page are analysed; anything else (for example files from an older page version) is ignored.
    valid = ["mouse", "touchpad", "touchscreen"]
    unknown = df[~df["device"].isin(valid)]
    if len(unknown):
        print(f"Ignored {len(unknown)} rows from devices that are not offered by the page: {sorted(unknown['device'].astype(str).unique())}")
        df = df[df["device"].isin(valid)]
    if df.empty: raise SystemExit("No data left for mouse, touchpad or touchscreen.")
    # Integrity checks before any statistics
    key = ["participant", "device", "block", "attempt", "trial"] if "attempt" in df else ["participant", "device", "block", "trial"]
    dup = df.duplicated(subset=key, keep=False)
    if dup.any():
        raise SystemExit(f"{dup.sum()} duplicated trials found (same participant/device/block/trial). "
                         "Two files probably share one player ID, or a file was copied twice. Fix data/ and rerun.")
    if "ptype" in df:
        ok = ((df["device"] == "touchscreen") & df["ptype"].isin(["touch", "pen"])) | ((df["device"].isin(["mouse", "touchpad"])) & (df["ptype"] == "mouse")) | df["ptype"].isna()
        if (~ok).any(): print(f"WARNING: {(~ok).sum()} trials whose input type does not match the declared device.")
    # Data quality: remove accidental double clicks and blocks where the person was clearly not aiming
    n0 = len(df); df = df[(df["mt_ms"] >= 100) & (df["mt_ms"] <= args.max_mt)]; short = n0 - len(df)
    keys = ["device", "participant", "block"] + (["attempt"] if "attempt" in df else [])
    err = df.groupby(keys)["hit"].transform(lambda h: 1 - h.mean())
    bad = df[err > args.max_err].groupby(keys).ngroups
    total_blocks = df.groupby(keys).ngroups
    before = set(df["participant"]); df = df[err <= args.max_err]
    print(f"Excluded {short} trials with MT < 100 ms or > {args.max_mt:.0f} ms and {bad} of {total_blocks} blocks with miss rate > {args.max_err:.0%}.")
    if bad:
        left = df.groupby("participant").size().reindex(sorted(before), fill_value=0)
        print("Participants with few trials left (check them):", list(left[left < 60].index))
    if df.empty: raise SystemExit("No data left after exclusions.")
    os.makedirs("results", exist_ok=True)

    # Effective width per participant x device x condition (MacKenzie): We = 4.133 * SD(dx)
    g = df.groupby(["device", "participant", "W", "D"])
    cond = g.agg(mt=("mt_ms", "mean"), sd_dx=("dx", "std"), err=("hit", lambda h: 1 - h.mean()), n=("hit", "size")).reset_index()
    cond["We"] = 4.133 * cond["sd_dx"]
    cond["ID"] = np.log2(cond["D"] / cond["W"] + 1)
    cond["IDe"] = np.log2(cond["D"] / cond["We"] + 1)
    cond["TP"] = cond["IDe"] / (cond["mt"] / 1000)           # bits per second

    # Model fit per device: MT = a + b * ID (on condition means across participants)
    fits = []
    plt.figure(figsize=(6, 4))
    for dev, d in cond.groupby("device"):
        m = d.groupby("ID")["mt"].mean().reset_index()
        res = stats.linregress(m["ID"], m["mt"])
        fits.append(dict(device=dev, a_ms=res.intercept, b_ms_per_bit=res.slope, R2=res.rvalue ** 2, p=res.pvalue,
                         throughput_bps=d["TP"].mean(), throughput_sd=d["TP"].std(), error_rate=d["err"].mean(),
                         participants=d["participant"].nunique()))
        plt.scatter(m["ID"], m["mt"], label=f"{dev} (R²={res.rvalue**2:.2f})")
        xs = np.linspace(m["ID"].min(), m["ID"].max(), 20)
        plt.plot(xs, res.intercept + res.slope * xs)
    plt.xlabel("Index of difficulty ID (bits)"); plt.ylabel("Movement time (ms)")
    plt.title("Fitts's Law fit"); plt.legend(); plt.tight_layout(); plt.savefig("results/fitts_fit.png", dpi=200)

    out = pd.DataFrame(fits).round(3)
    out.to_csv("results/summary.csv", index=False)
    print(out.to_string(index=False))

    # Throughput comparison
    devs = list(cond["device"].unique())
    if len(devs) == 2:
        pt = cond.groupby(["participant", "device"])["TP"].mean().unstack().dropna()
        if len(pt) >= 3:
            t = stats.ttest_rel(pt[devs[0]], pt[devs[1]])
            print(f"\nPaired t-test on throughput ({devs[0]} vs {devs[1]}): t={t.statistic:.2f}, p={t.pvalue:.3f}, n={len(pt)}")
    plt.figure(figsize=(4, 4))
    cond.groupby("device")["TP"].mean().plot.bar(yerr=cond.groupby("device")["TP"].std(), capsize=4)
    plt.ylabel("Throughput (bits/s)"); plt.tight_layout(); plt.savefig("results/throughput.png", dpi=200)

if __name__ == "__main__":
    main()
