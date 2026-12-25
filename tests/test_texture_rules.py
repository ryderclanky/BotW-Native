"""Regression checks for native-size subtitle and popup render targets."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def rule(width, height, *, depth=1, fmt="0x01a", tilemode=4):
    return f"""[TextureRedefine]
width = {width}
height = {height}
depth = {depth}
formats = {fmt}
tilemodes = {tilemode}
overwriteWidth = ($width/$gameWidth) * {width}
overwriteHeight = ($height/$gameHeight) * {height}

"""


class TextureRulesTest(unittest.TestCase):
    def test_letter_boxes_not_scaled_but_similar_textures_are(self):
        native_sizes = [(512, 96), (500, 94), (480, 32), (464, 28)]
        source = "".join(rule(*size) for size in native_sizes)
        source += rule(512, 96, depth=2)
        source += rule(500, 94, fmt="0x019")
        source += rule(480, 32, tilemode=5)
        source += rule(293, 185)

        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "rules.txt"
            output_path = Path(directory) / "rules.inc"
            input_path.write_text(source, encoding="utf-8")
            subprocess.run(
                [sys.executable, str(ROOT / "tools/gen_texture_rules.py"),
                 str(input_path), str(output_path)],
                check=True,
            )
            rows = [line for line in output_path.read_text(encoding="utf-8").splitlines()
                    if line.startswith("    {")]

        self.assertEqual(len(rows), 4)
        for width, height in native_sizes:
            prefix = f"    {{{width}, {height}, 1, {{0x01a}}, {{}}, {{0x004}},"
            self.assertFalse(any(row.startswith(prefix) for row in rows))
        self.assertTrue(any(row.startswith("    {512, 96, 2, {0x01a},") for row in rows))
        self.assertTrue(any(row.startswith("    {500, 94, 1, {0x019},") for row in rows))
        self.assertTrue(any(row.startswith("    {480, 32, 1, {0x01a}, {}, {0x005},")
                            for row in rows))
        self.assertTrue(any(row.startswith("    {293, 185, 1, {0x01a},") for row in rows))

    def test_checked_in_table_omits_letter_boxes(self):
        table = (ROOT / "runtime/cemu_shims/botw_texture_rules.inc").read_text(
            encoding="utf-8"
        )
        for width, height in [(512, 96), (500, 94), (480, 32), (464, 28)]:
            self.assertNotIn(
                f"{{{width}, {height}, 1, {{0x01a}}, {{}}, {{0x004}},", table
            )
        self.assertIn("{293, 185, 1, {0x01a},", table)


if __name__ == "__main__":
    unittest.main()
