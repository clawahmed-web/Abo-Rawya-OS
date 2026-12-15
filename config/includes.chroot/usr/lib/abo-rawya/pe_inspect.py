"""Read-only PE metadata for launch compatibility review, not malware detection."""
import os
import stat
import struct
from pathlib import Path
from dataclasses import dataclass


@dataclass(frozen=True)
class PEInfo:
    architecture: str
    bits: int
    kind: str
    subsystem: int


def inspect_pe(path):
    """Inspect bounded headers only; never execute or load the executable."""
    p = Path(path)
    if p.suffix.lower() not in (".exe", ".dll", ".sys"):
        raise ValueError("Unsupported executable extension")
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise ValueError("Expected a regular file")
        stream = os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise
    with stream:
        dos = stream.read(64)
        if len(dos) != 64 or dos[:2] != b"MZ":
            raise ValueError("Invalid DOS header")
        offset = struct.unpack_from("<I", dos, 60)[0]
        if not 64 <= offset <= min(st.st_size - 24, 1048576):
            raise ValueError("Invalid PE header offset")
        stream.seek(offset)
        header = stream.read(24)
        if len(header) != 24 or header[:4] != b"PE\0\0":
            raise ValueError("Invalid PE signature")
        machine, sections, _, _, _, opt_size, flags = struct.unpack("<HHIIIHH", header[4:])
        if not 1 <= sections <= 96 or not 70 <= opt_size <= 4096:
            raise ValueError("Invalid PE header dimensions")
        if offset + 24 + opt_size + sections * 40 > st.st_size:
            raise ValueError("Truncated PE headers")
        opt = stream.read(opt_size)
        if len(opt) != opt_size:
            raise ValueError("Truncated optional header")
        magic = struct.unpack_from("<H", opt)[0]
        architectures = {0x14c: ("x86", 32, 0x10b, 96),
                         0x8664: ("x86_64", 64, 0x20b, 112),
                         0xaa64: ("arm64", 64, 0x20b, 112)}
        if machine not in architectures:
            raise ValueError("Unsupported PE architecture")
        arch, bits, expected_magic, minimum = architectures[machine]
        if magic != expected_magic or opt_size < minimum or not flags & 2:
            raise ValueError("Inconsistent PE optional header or flags")
        subsystem = struct.unpack_from("<H", opt, 68)[0]
        kind = "driver-or-native" if subsystem == 1 or p.suffix.lower() == ".sys" else (
            "library" if flags & 0x2000 or p.suffix.lower() == ".dll" else "application")
        return PEInfo(arch, bits, kind, subsystem)
