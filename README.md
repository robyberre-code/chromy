# Chromy

A Chromium browser for Android with desktop extensions, no ads and no telemetry.

Status: early development. Planned for 1.0: controls within reach of one hand, a built-in ad blocker with per-site
controls, an extension manager with profiles, and page summaries that run on the device.

## Build

Chromium only builds on Linux. This repository builds on free GitHub runners:

- **verify** runs on every push: scripts, patches, `gn gen` and the Java code.
- **build** (manual) compiles the APK in several chained runs. Choose `arm64` for phones or `x64` for the emulator.

The build itself has no secrets and produces an unsigned APK. A separate job signs it on a clean runner: it runs only for
commits on `main` and waits for the owner's approval in the `release` environment, which holds the secrets `KEYSTORE`
(base64), `KEY_ALIAS`, `STORE_PASSWORD` and `KEY_PASSWORD`. It refuses to publish an APK that is not signed by Chromy's
certificate.

| Path | Content |
|---|---|
| `chromy/` | Everything specific to Chromy: patches, branding, logos, version |
| `companion/` | The built-in extension, Chromy Companion, and its packed `.crx` |
| `chromy.sh` | Build steps used by the workflows |
| `patch.sh`, `common.sh`, `args.gn` | From Titanium Browser |

## Credits and license

Chromy is a fork of [Titanium Browser for Android](https://github.com/jqssun/android-titanium-browser) by jqssun, which builds
on [Vanadium](https://github.com/GrapheneOS/Vanadium) by GrapheneOS and on [Chromium](https://www.chromium.org/). It is not
affiliated with any of them, or with Google.

Chromy Companion in `companion/` is [Titanium Extension for Android](https://github.com/jqssun/android-titanium-extension) by
jqssun (GPL-2.0, commit `d82ca42`), changed on 2026-12-30: new name, description and icons. Files taken from Titanium Browser
that Chromy has changed say so in their first lines; the full history is in the git log.

The content filter that Chromy inherits from Vanadium ships with [EasyList, EasyPrivacy](https://easylist.to/) and the
[Adblock Warning Removal List](https://github.com/easylist/antiadblockfilters), unchanged, by The EasyList authors. They are
used here under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/), one of the two licences
[they are offered under](https://easylist.to/pages/licence.html).

Licensed under [GPL-2.0](LICENSE).
