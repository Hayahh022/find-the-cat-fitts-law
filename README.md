# Find the Cat: a Fitts's Law pointing study

Browser experiment that measures pointing speed and accuracy on mouse, touchpad and touchscreen, and tests whether movement time follows Fitts's Law: `MT = a + b * log2(D/W + 1)`. It runs entirely in the browser: no server, no uploads.

| Consent | Game (desktop) | Game (phone) |
|---|---|---|
| ![](docs/screenshots/consent.png) | ![](docs/screenshots/game-desktop.png) | ![](docs/screenshots/game-phone.png) |

## Run
1. Open `index.html`.
2. Accept the consent text, enter a player code (for example `P01`), choose the device, press Start.
3. Save the CSV at the end into a `data/` folder.
4. `pip install -r requirements.txt`, then `python analyze.py`. Use `python analyze.py --simulate` to test the script with fake data.

## Task
- Reciprocal 1D pointing: two zones of width W, centres D apart. The cat moves to the other zone when hit.
- 9 levels (3 widths x 3 distances) in random order, 11 clicks each. The first click starts the clock and is not recorded.
- Desktop: W = 16, 32, 64 px; D = 128, 256, 512 px. Touchscreens and narrow screens: W = 24, 40, 64 px; D scaled to the screen width. The layout is saved in every row.
- More than 5 misses in a level repeats it (up to 3 attempts).
- Only the declared device is accepted (mouse, touch or pen). Mouse and touchpad both report "mouse", so that choice is trusted.
- Pause (button, Esc, tab switch, window resize) and Resume restarts the level. Exit deletes the run. Only finished level attempts are saved.
- Every player reads and accepts a short consent text first.

## Measurement validity
- The cat is exactly W px wide, the same as the hit zone.
- Horizontal hit test only: `|x_click - x_centre| <= W/2`.
- Movement time is the difference between `pointerdown` event timestamps. Check: clicks 400 ms apart measured 412 ms (median).
- The next target appears immediately. Animations last under 300 ms and are drawn on top. The play area is static.
- The cat alternates between two known spots, so there is no search time.
- No sound, timer or score. Right and middle clicks and extra fingers are ignored.
- The analysis drops clicks under 100 ms or over 5 s and blocks with over 25% misses, and stops on duplicate trials.

## Privacy and security
- No network requests. A strict Content-Security-Policy blocks all outgoing connections. Tested: fetch, XHR, sendBeacon, WebSocket, image, script and iframe requests were blocked.
- No cookies, localStorage, sessionStorage or IndexedDB. Data stays in memory until the participant saves the CSV.
- The only identifier is a validated player code. No names are collected.
- Fonts and artwork are embedded; nothing loads from third parties. No JavaScript libraries.
- `.gitignore` blocks `data/*.csv`.

## Pilot results
Small pilot; the same person can appear under more than one device. Aggregated numbers: `docs/summary.csv`. Raw files are not published.

| Device | People | a (ms) | b (ms/bit) | R2 | Throughput (bits/s, mean +/- SD) | Error rate |
|---|---|---|---|---|---|---|
| mouse | 4 | 84 | 251 | 0.95 | 3.71 +/- 1.15 | 5.4% |
| touchpad | 3 | 276 | 266 | 0.84 | 2.99 +/- 0.97 | 3.3% |
| touchscreen (finger-sized layout) | 2 | 94 | 112 | 0.82 | 7.12 +/- 0.77 | 6.4% |

<img src="docs/fitts_fit.png" alt="Fitted line of movement time against index of difficulty for each device" width="49%"> <img src="docs/throughput.png" alt="Throughput per device" width="40%">

Left: mean movement time per difficulty level with the fitted line `MT = a + b*ID` for each device. Right: mean throughput; error bars show the standard deviation across people and levels.

- Movement time rises roughly linearly with difficulty on every device (R2 0.82 to 0.95, computed on condition means, which is optimistic).
- Error rates are 3% to 6%.
- Mouse and touchpad slopes are similar (251 and 266 ms/bit); the touchpad differs mainly in its larger intercept (276 ms against 84 ms).
- This does not show that touch is faster than the mouse: different layout, different people, 2 participants.
- No test between devices was run: samples are too small, and the script's paired t-test needs exactly two devices.
- The `p` column in `summary.csv` tests the slope across difficulty levels, not differences between devices.

## Limitations
- Very small convenience sample (2 to 4 people per device) and uncontrolled hardware.
- Browser timing has about 0.1 to 1 ms resolution plus a constant display latency.
- Mouse and touchpad cannot be told apart by the browser.
- 1D task only. Touchscreen and desktop layouts differ, so compare devices through throughput.
- The page background animates around the play area (same for everyone). Set `PAGE_MOTION_DURING_TRIALS = false` at the top of the script to turn it off.
- With "reduce motion" enabled in the system, the hit animation and moving background are off (`reduced_motion` column).
- Browser zoom or rotating the phone during a run pauses the game.
- The consent text is short and names no researcher or contact.
- Automated tests ran in Chromium only (desktop and emulated phones and tablets).

## CSV columns
`participant, device, ptype, layout, reduced_motion, consent, bg_motion, block, attempt, trial, W, D, ID, hit, dx, mt_ms`
(`dx`: click offset from the target centre in px; `mt_ms`: time since the previous accepted click; `bg_motion`: 1 if the background animation was running.)

## Credits and licence
- Code: MIT (`LICENSE`).
- Fonts: Pixelify Sans and Silkscreen, SIL Open Font License 1.1 (`licenses/`).
- Background: "Free Nature Backgrounds Pixel Art" by Craftpix (https://craftpix.net), free licence (https://craftpix.net/file-licenses/).
- The cat sprite is drawn in code.

Author: Hayah Jamima, Jyothi Engineering College, 2026.
