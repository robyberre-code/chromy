"""Give the renamed messages their translations back.

Vanadium's patches rename the product in the English messages and in the translations,
but a translation is looked up by a hash of the English text. Every renamed message
therefore loses its translation and shows in English. For each message that differs
from the unpatched release only by the product name, this copies the old translation
to the new hash. It uses Chromium's own grit to compute the hashes.

    python3 chromy/retranslate.py <chromium/src> <git ref of the unpatched release>
"""
import collections
import os
import pathlib
import re
import subprocess
import sys
import tempfile

BRAND = re.compile(r"Google Chrome|Chromium|Chrome|Vanadium|Titanium|Chromy")
PART = re.compile(r'<part\s+file="([^"]+)"')
TRANSLATION = re.compile(r'<translation id="(\d+)".*?</translation>\n?', re.S)
END = "</translationbundle>"


def messages(grd: pathlib.Path):
    """name -> [(id, text)] for the translatable messages of a .grd, and its .xtb files."""
    from grit import grd_reader
    from grit.node import message, node_io

    root = grd_reader.Parse(os.fspath(grd), skip_validation_checks=True)
    found, xtbs = collections.defaultdict(list), []
    for node in root.Preorder():
        if isinstance(node, message.MessageNode) and node.IsTranslateable():
            for clique in node.GetCliques():
                found[node.attrs["name"]].append((clique.GetId(), clique.GetMessage().GetPresentableContent()))
        elif isinstance(node, node_io.FileNode):
            xtbs.append(grd.parent / node.attrs["path"])
    return found, xtbs


def renamed(old_grd: pathlib.Path, new_grd: pathlib.Path):
    """({old id: new id} for the messages where only the product name changed, the .xtb files)."""
    old, (new, xtbs) = messages(old_grd)[0], messages(new_grd)
    ids = {}
    for name, now in new.items():
        before = old.get(name, [])
        if len(before) != len(now):
            continue
        for (old_id, old_text), (new_id, new_text) in zip(before, now):
            if old_id != new_id and BRAND.sub("#", old_text) == BRAND.sub("#", new_text):
                ids[old_id] = new_id
    return ids, xtbs


def retranslate(xtb: pathlib.Path, ids: dict) -> int:
    text = xtb.read_bytes().decode("utf-8")
    present = {m.group(1): m.group(0) for m in TRANSLATION.finditer(text)}
    added = {}  # two old messages can become the same new one: a translation must appear only once
    for old, new in sorted(ids.items()):
        if old in present and new not in present and new not in added:
            added[new] = present[old].replace(f'id="{old}"', f'id="{new}"', 1).rstrip("\n") + "\n"
    if added:
        head, end, tail = text.rpartition(END)
        assert end, f"{xtb}: no {END}"
        text = head + "".join(added.values()) + end + tail
        seen = [m.group(1) for m in TRANSLATION.finditer(text)]
        assert len(seen) == len(set(seen)), f"{xtb}: a translation would appear twice"
        xtb.write_bytes(text.encode("utf-8"))
    return len(added)


def run(pairs) -> None:
    """pairs: (old .grd, new .grd) of every message file the patches changed."""
    total = collections.Counter()
    for old_grd, new_grd in pairs:
        try:
            ids, xtbs = renamed(old_grd, new_grd)
        except Exception as error:  # a file the Android build may not even use: report it and go on
            print(f"retranslate: skipped {new_grd}: {type(error).__name__}: {error}")
            total["skipped"] += 1
            continue
        total["messages"] += len(ids)
        for xtb in xtbs if ids else []:
            if xtb.is_file():
                added = retranslate(xtb, ids)
                total["translations"] += added
                total["files"] += bool(added)
            else:
                total["missing"] += 1
    print("retranslate: {messages} renamed messages, {translations} translations restored "
          "in {files} files; {missing} translation files missing, {skipped} message files skipped".format_map(total))
    if not total["translations"]:
        sys.exit("retranslate: nothing restored, upstream's rebranding has changed: check and adapt or drop this step")


def git(src, *args) -> str:
    return subprocess.run(["git", "-C", os.fspath(src), *args], check=True, capture_output=True).stdout.decode("utf-8")


def main(src: pathlib.Path, ref: str) -> None:
    sys.path.insert(0, os.fspath(src / "tools" / "grit"))
    # every .grd whose own text or whose parts were changed since the release
    parent = {}
    for name in git(src, "ls-files", "*.grd", "*.grdp").split("\n"):
        if name:
            for part in PART.findall((src / name).read_text(encoding="utf-8", errors="replace")):
                parent[os.path.normpath(os.path.join(os.path.dirname(name), part)).replace(os.sep, "/")] = name
    grds = set()
    for name in git(src, "diff", "--name-only", ref, "--", "*.grd", "*.grdp").split("\n"):
        while name in parent:
            name = parent[name]
        if name.endswith(".grd") and (src / name).is_file():
            grds.add(name)

    with tempfile.TemporaryDirectory() as tmp:
        old_root, pairs = pathlib.Path(tmp), []

        def restore(name: str) -> bool:  # the release's copy of a message file and of its parts
            try:
                text = git(src, "show", f"{ref}:{name}")
            except subprocess.CalledProcessError:
                return False
            target = old_root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(text.encode("utf-8"))
            for part in PART.findall(text):
                restore(os.path.normpath(os.path.join(os.path.dirname(name), part)).replace(os.sep, "/"))
            return True

        for name in sorted(grds):
            if restore(name):
                pairs.append((old_root / name, src / name))
        print(f"retranslate: {len(pairs)} message files changed since {ref}")
        run(pairs)


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]).resolve(), sys.argv[2])
