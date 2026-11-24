import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'apps' / 'peppery-welcome'))
from system_info import read_system, _format_bytes


class TestSystemInfo(unittest.TestCase):
    def test_units(self):
        self.assertEqual(_format_bytes(1024 ** 3), '1.0 GiB')

    def test_required_fields(self):
        data = read_system()
        for key in ('Distribuição base', 'CPU', 'RAM', 'Kernel', 'Utilizador'):
            self.assertTrue(data[key], f'Campo vazio: {key}')


if __name__ == '__main__':
    unittest.main()
