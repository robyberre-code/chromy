"""Show "Chromy" to the user wherever Vanadium's patches show "Vanadium".

Only translatable resources are changed. Class, file and directory names are left
to common.sh, which turns them into "Titanium": keeping upstream's names makes
merging its updates simple.
"""
import pathlib
import re
import sys

VISIBLE = re.compile(r"(\.grd|\.grdp|\.xtb|/channel_constants\.xml)$")
SECTION = re.compile(r"^diff --git a/(\S+) b/(\S+?)\r?$")


def brand(patch: str) -> tuple[str, int]:
    out, visible, in_hunk, count = [], False, False, 0
    for line in patch.split("\n"):
        section = SECTION.match(line)
        if section:
            visible, in_hunk = bool(VISIBLE.search(section.group(2))), False
        elif line.startswith("@@ "):
            in_hunk = True
        elif visible and in_hunk and "Vanadium" in line:
            count += line.count("Vanadium")
            # upstream's rebranding left a stray letter in one translation: "Vanadiumb"
            line = line.replace("Vanadiumb", "Vanadium").replace("Vanadium", "Chromy")
        out.append(line)
    return "\n".join(out), count


def main(folder: str) -> None:
    total = files = 0
    for path in sorted(pathlib.Path(folder).glob("*.patch")):
        text = path.read_bytes().decode("utf-8", "surrogateescape")
        branded, count = brand(text)
        if count:
            path.write_bytes(branded.encode("utf-8", "surrogateescape"))
            total, files = total + count, files + 1
    print(f"brand: {total} strings in {files} patches")
    if not total:
        sys.exit("brand: nothing to rename, upstream's patches have changed")


if __name__ == "__main__":
    main(sys.argv[1])
