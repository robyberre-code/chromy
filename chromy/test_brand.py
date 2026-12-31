"""Checks brand.py against the real Vanadium patches, without changing them."""
import pathlib
import re
import unittest

from brand import brand

PATCHES = pathlib.Path(__file__).resolve().parent.parent / "vanadium" / "patches"
HEADER = re.compile(r"^(diff --git|index |--- |\+\+\+ |@@ |rename |new file|deleted file|similarity)")


class Brand(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs = {}
        for path in sorted(PATCHES.glob("*.patch")):
            text = path.read_bytes().decode("utf-8", "surrogateescape")
            cls.pairs[path.name] = (text, brand(text)[0])

    def changed(self):
        for name, (before, after) in self.pairs.items():
            old, new = before.split("\n"), after.split("\n")
            self.assertEqual(len(old), len(new), name)
            yield from ((name, a, b) for a, b in zip(old, new) if a != b)

    def test_renames_the_app(self):
        added = [b for _, _, b in self.changed()]
        self.assertTrue(any('name="app_name"' in b and ">Chromy<" in b for b in added))
        self.assertGreater(len(added), 1000)

    def test_never_touches_patch_structure(self):
        for name, before, after in self.changed():
            self.assertFalse(HEADER.match(before), f"{name}: {before[:120]}")
            self.assertEqual(before[0], after[0], name)
            self.assertEqual(before.replace("Vanadiumb", "Vanadium").replace("Vanadium", "Chromy"), after, name)
            self.assertNotIn("Chromyb", after, name)

    def test_leaves_no_visible_vanadium_in_app_strings(self):
        left = [
            (name, line[:160])
            for name, (_, after) in self.pairs.items()
            for line in after.split("\n")
            if re.match(r"^\+\s*<(string|translation|message)\b.*Vanadium", line)
        ]
        self.assertEqual(left, [])


if __name__ == "__main__":
    unittest.main()
