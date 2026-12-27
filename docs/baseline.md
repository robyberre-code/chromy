# Baseline, 2026-12-27

What unmodified Chromium does on the test emulator, to compare Chromy against.

## Setup

- Google's `AndroidDesktop_x64` snapshot, Chromium 162.0.8243.0, package `org.chromium.chrome`.
- Emulator: Android 15 (API 35) x86_64, 1080x2400, 4 cores, 3 GB RAM, `-gpu host`, no window.
- The PC was busy (76% CPU, 1-3 GB of free RAM), so treat timings as rough. Repeat them side by side when comparing builds.

## Results

| Check | Result |
|---|---|
| Cold start, `am start -W`, 10 launches after one warm-up | median 853 ms (704-936) |
| Memory, 10 tabs and 4 extensions | 782 MB PSS over 12 processes |
| uBlock Origin Lite, Dark Reader, Bitwarden, Tampermonkey from the Chrome Web Store | installed; background workers running after an app restart |
| uBlock Origin (Manifest V2) | the store answers "This item is not available" when signed out |
| Extensions list and Dark Reader popup, tablet size (1600x2560, 280 dpi) | work |
| "Open extensions menu", phone size | **app crashes**, `NullPointerException` in `ChromeTabbedActivity` |
| Bottom bar (home, new tab, tabs, menu) on a phone | on by default; the address bar stays on top |

## What this means for Chromy

- With a phone user agent the store offers only "Add to Desktop". The tests above used a desktop user agent. `patch.sh` requests the desktop site for the store; check it on our APK.
- Opening the extensions menu on a phone must be in every smoke test.
- uBlock Origin needs installation from a file or another store.

## Emulator limits

- **arm64 builds cannot be tested here.** Titanium 159.0.8154.112 arm64 crashed on 4 launches out of 4 while running under ARM translation (`libndk_translation`). Test x64 builds here and arm64 builds on a real phone.
- **Use `-gpu host`.** With SwiftShader, Chromium's GPU process aborted three times in a row, and the emulator itself crashed once.
