"""Turn a QEMU screendump (PPM) into a PNG, with no third-party packages.

The boot jobs capture raw PPM frames. A PNG is what a person can actually open,
so the evidence artifact carries both.
"""
import struct
import sys
import zlib
from pathlib import Path


def read_ppm(data):
    if not data.startswith(b"P6"):
        raise ValueError("Only binary P6 PPM is supported")
    fields = []
    index = 2
    while len(fields) < 3:
        while index < len(data) and data[index:index + 1].isspace():
            index += 1
        if index < len(data) and data[index:index + 1] == b"#":
            while index < len(data) and data[index:index + 1] != b"\n":
                index += 1
            continue
        start = index
        while index < len(data) and not data[index:index + 1].isspace():
            index += 1
        if start == index:
            raise ValueError("Truncated PPM header")
        fields.append(int(data[start:index]))
    index += 1
    width, height, maximum = fields
    if maximum != 255:
        raise ValueError(f"Unsupported PPM max value {maximum}")
    pixels = data[index:index + width * height * 3]
    if len(pixels) != width * height * 3:
        raise ValueError("Truncated PPM pixel data")
    return width, height, pixels


def write_png(width, height, pixels, target):
    rows = bytearray()
    stride = width * 3
    for y in range(height):
        rows.append(0)
        rows += pixels[y * stride:(y + 1) * stride]

    def chunk(kind, payload):
        body = kind + payload
        return (struct.pack(">I", len(payload)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
           + chunk(b"IDAT", zlib.compress(bytes(rows), 6)) + chunk(b"IEND", b""))
    Path(target).write_bytes(png)
    return len(png)


def main(argv):
    if len(argv) != 3:
        print("usage: ppm_to_png.py INPUT.ppm OUTPUT.png", file=sys.stderr)
        return 2
    width, height, pixels = read_ppm(Path(argv[1]).read_bytes())
    size = write_png(width, height, pixels, argv[2])
    print(f"wrote {argv[2]} ({width}x{height}, {size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
