# SPDX-License-Identifier: GPL-2.0-only OR MIT
import struct
import unittest

from tools.kernel_crc import read_exports


class ExportTests(unittest.TestCase):
    def fixture(self):
        data = bytearray(64)
        data[0:8] = b'foo\0bar\0'
        struct.pack_into('<iii', data, 16, 0, -20, 0)
        struct.pack_into('<iii', data, 28, 0, -28, 0)
        struct.pack_into('<II', data, 40, 0x89abcdef, 0x12345678)
        return data

    def test_signed_names_and_unsigned_crcs(self):
        self.assertEqual(read_exports(self.fixture(), 16, 40, 2), [
            {'name': 'foo', 'crc': '0x89abcdef', 'export_offset': 16, 'crc_offset': 40},
            {'name': 'bar', 'crc': '0x12345678', 'export_offset': 28, 'crc_offset': 44},
        ])

    def test_invalid_ranges(self):
        for args in [(-1, 40, 2), (16, 63, 2), (16, 40, -1), (60, 40, 2), (16, 16, 2)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                read_exports(self.fixture(), *args)

    def test_bad_name_pointer(self):
        data = self.fixture()
        struct.pack_into('<i', data, 20, -21)
        with self.assertRaises(ValueError):
            read_exports(data, 16, 40, 2)

    def test_duplicate_name(self):
        data = self.fixture()
        struct.pack_into('<i', data, 32, -32)
        with self.assertRaises(ValueError):
            read_exports(data, 16, 40, 2)

    def test_unterminated_or_non_ascii_name(self):
        for name in [b'x' * 64, b'\xff\0']:
            data = self.fixture()
            data.extend(name)
            struct.pack_into('<i', data, 20, 64 - 20)
            with self.assertRaises(ValueError):
                read_exports(data, 16, 40, 2)


if __name__ == '__main__':
    unittest.main()
