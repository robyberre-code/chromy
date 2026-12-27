# Chromy

A Chromium browser for Android with desktop extensions, no ads and no telemetry.

Status: early development. Planned for 1.0: controls within reach of one hand, a built-in ad blocker with per-site
controls, an extension manager with profiles, and page summaries that run on the device.

## Build

Chromium only builds on Linux. This repository builds on free GitHub runners:

- **verify** runs on every push: scripts, patches, `gn gen` and the Java code.
- **build** (manual) compiles the APK in several chained runs. Choose `arm64` for phones or `x64` for the emulator.

Signing needs two repository secrets, both base64: `STORE_TEST_JKS` (the keystore) and `LOCAL_TEST_JKS` (a file that sets
`keyAlias`, `keyPassword` and `storePassword`).

| Path | Content |
|---|---|
| `chromy/` | Everything specific to Chromy: patches, branding, version |
| `chromy.sh` | Build steps used by the workflows |
| `patch.sh`, `common.sh`, `args.gn` | From Titanium Browser |

## Credits and license

Chromy is a fork of [Titanium Browser for Android](https://github.com/jqssun/android-titanium-browser) by jqssun, which builds
on [Vanadium](https://github.com/GrapheneOS/Vanadium) by GrapheneOS and on [Chromium](https://www.chromium.org/). It is not
affiliated with any of them, or with Google.

Licensed under [GPL-2.0](LICENSE).
