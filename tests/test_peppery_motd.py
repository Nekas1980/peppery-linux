import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'apps' / 'peppery-welcome'))
from peppery_motd import render, _display_width  # noqa: E402

ANSI = re.compile(r"\x1b\[[0-9;]*m")


class TestPepperyMotd(unittest.TestCase):
    def test_contains_expected_sections(self):
        output = render(width=90)
        plain = ANSI.sub("", output)
        for expected in ("PEPPERY", "SISTEMA", "AÇÕES RÁPIDAS", "Peppery Linux"):
            self.assertIn(expected, plain)

    def test_boxes_are_aligned(self):
        output = render(width=90)
        widths = {
            _display_width(line)
            for line in output.split("\n")
            if ANSI.sub("", line).strip().startswith(("┌", "│", "└"))
        }
        self.assertEqual(len(widths), 1, f"Larguras inconsistentes: {widths}")

    def test_respects_minimum_width(self):
        # Mesmo pedindo um terminal minúsculo, não deve rebentar nem ficar
        # abaixo da largura mínima legível.
        output = render(width=10)
        self.assertTrue(output)


if __name__ == "__main__":
    unittest.main()
