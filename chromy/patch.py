"""Chromy's own changes to the Chromium tree: links, credits and logos.

Runs after patch.sh, from chromy.sh. Every edit must match exactly once and every
replaced file must already exist, so a Chromium update that moves something stops
the build instead of leaving the old text or logo in place.

    python3 chromy/patch.py <chromium/src>
"""
import pathlib
import shutil
import sys

from PIL import Image

from logo import logo, wordmark

HERE = pathlib.Path(__file__).resolve().parent
REPO = "https://github.com/robyberre-code/chromy"

EDITS = [
    # the help icon in the settings
    ("chrome/browser/feedback/android/java/src/org/chromium/chrome/browser/feedback/HelpAndFeedbackLauncherDelegate.java",
     '"https://grapheneos.org/usage#web-browsing"',
     f'"{REPO}#readme"'),
    # Settings > About > Legal information: where Chromy's license and credits are
    ("chrome/android/java/res/values/values.xml",
     "</resources>",
     '    <string name="chromy_credits_title" translatable="false">Chromy license and credits</string>\n'
     f'    <string name="chromy_credits_url" translatable="false">{REPO}#credits-and-license</string>\n'
     "</resources>"),
    ("chrome/android/java/res/xml/legal_information_preferences.xml",
     '        app:url="@string/open_source_license_url" />\n',
     '        app:url="@string/open_source_license_url" />\n'
     "    <org.chromium.chrome.browser.about_settings.HyperlinkPreference\n"
     '        android:key="chromy_credits"\n'
     '        android:title="@string/chromy_credits_title"\n'
     '        app:url="@string/chromy_credits_url" />\n'),
]

# files of chromy/res that take the place of Chromium's
FILES = {
    "ic_chrome.xml": "components/browser_ui/styles/android/java/res/drawable/ic_chrome.xml",
    "chrome_product_vd_24.xml": "components/browser_ui/media/android/java/res/drawable/chrome_product_vd_24.xml",
    "settings_chrome_product_24dp.xml": "chrome/android/java/res/drawable/settings_chrome_product_24dp.xml",
    "chrome_logo_24dp.xml": "chrome/android/java/res/drawable/chrome_logo_24dp.xml",
    "chrome_logo_on_circular_background.xml": "chrome/android/java/res/drawable/chrome_logo_on_circular_background.xml",
    "chrome_logo_dark.svg": "ui/webui/resources/images/chrome_logo_dark.svg",
}

# square logos, redrawn at the size of the original
LOGOS = [
    "chrome/app/theme/default_100_percent/chromium/product_logo_16.png",
    "chrome/app/theme/default_100_percent/chromium/product_logo_32.png",
    "chrome/app/theme/default_200_percent/chromium/product_logo_16.png",
    "chrome/app/theme/default_200_percent/chromium/product_logo_32.png",
    "components/resources/default_100_percent/chromium/favicon_product.png",
    "components/resources/default_200_percent/chromium/favicon_product.png",
    *(f"chrome/app/theme/chromium/product_logo_{size}.png" for size in (16, 24, 48, 64, 128, 256)),
]

# the icon of the new tab page and of the internal pages, in the grey that the app then tints
GREY_MARKS = [f"chrome/browser/ui/android/favicon/java/res/drawable-{density}/chromelogo16.png"
              for density in ("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi")]
GREY_MARKS += [f"chrome/app/theme/default_{scale}_percent/common/favicon_ntp.png" for scale in (100, 200)]

# pictures with the logo and the name, such as the one of chrome://version: file -> colour of the name
WORDMARKS = {f"{folder}/default_{scale}_percent/chromium/{name}.png": colour
             for scale in (100, 200)
             for folder, name, colour in (("components/resources", "product_logo", "#5f6368"),
                                          ("components/resources", "product_logo_white", "#ffffff"),
                                          ("chrome/app/theme", "product_logo_name_22", "#3c4043"),
                                          ("chrome/app/theme", "product_logo_name_22_white", "#ffffff"))}


def main(src: pathlib.Path) -> None:
    for name, old, new in EDITS:
        path = src / name
        text = path.read_text(encoding="utf-8")
        if text.count(old) != 1:
            sys.exit(f"patch: {name}: expected once, found {text.count(old)} times: {old.strip()[:70]}")
        path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
    for name, target in FILES.items():
        if not (src / target).is_file():
            sys.exit(f"patch: {target} is gone, {name} has nothing to replace")
        shutil.copyfile(HERE / "res" / name, src / target)
    for name in LOGOS + GREY_MARKS:
        with Image.open(src / name) as original:
            width, height = original.size
        if width != height:
            sys.exit(f"patch: {name} is {width}x{height}, not square")
        image = logo(width, mono=True, colour="#3c4043") if name in GREY_MARKS else logo(width)
        image.save(src / name)
    for name, colour in WORDMARKS.items():
        with Image.open(src / name) as original:
            width, height = original.size
        if width < 4 * height:
            sys.exit(f"patch: {name} is {width}x{height}, too narrow for the name")
        wordmark(width, height, colour).save(src / name)
    print(f"patch: {len(EDITS)} edits, {len(FILES)} files, {len(LOGOS) + len(GREY_MARKS)} logos, {len(WORDMARKS)} wordmarks")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))
