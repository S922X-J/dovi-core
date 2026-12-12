# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Read Linux LE PREL32 export tables paired with absolute u32 CRCs.

Caller must establish format/config and table offsets independently. Does not
parse ELF, recover symbols, execute targets, or establish ABI compatibility.
"""

import argparse
import json
from pathlib import Path
import struct


def read_exports(data, exports, crcs, count):
    if (min(exports, crcs, count) < 0
            or exports + count * 12 > len(data)
            or crcs + count * 4 > len(data)
            or (count and max(exports, crcs) < min(exports + count * 12, crcs + count * 4))):
        raise ValueError('invalid or overlapping table ranges')
    records = []
    names = set()
    for index in range(count):
        entry = exports + index * 12
        crc_offset = crcs + index * 4
        name_offset = entry + 4 + struct.unpack_from('<i', data, entry + 4)[0]
        if not 0 <= name_offset < len(data):
            raise ValueError('name pointer outside image')
        # shortcut: names must fit 512 bytes, revisit for other kernel formats.
        end = data.find(b'\0', name_offset, min(name_offset + 512, len(data)))
        if end < 0:
            raise ValueError('unterminated export name')
        name = data[name_offset:end].decode('ascii')
        if not name or any(not (c.isalnum() or c == '_') for c in name) or name in names:
            raise ValueError('invalid or duplicate export name')
        names.add(name)
        records.append(dict(name=name, crc=f'0x{struct.unpack_from("<I", data, crc_offset)[0]:08x}',
                            export_offset=entry, crc_offset=crc_offset))
    return records


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('exports', type=lambda value: int(value, 0), help='export table file offset')
    parser.add_argument('crcs', type=lambda value: int(value, 0), help='CRC table file offset')
    parser.add_argument('count', type=lambda value: int(value, 0))
    args = parser.parse_args()
    print(json.dumps(read_exports(args.image.read_bytes(), args.exports, args.crcs, args.count), indent=2))
