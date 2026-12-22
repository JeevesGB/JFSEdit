"""Filename hashing and the name lookup table."""
import base64, lzma

from .name_data import NAME_DATA


def jfs_hash(name):
    p = name.upper().encode("latin-1", "replace"); n = len(p); h = s = 0
    for j in range(n - 1, -1, -1):     # s is the running sum over p[j:]
        s += (p[j] + 19) * (p[j] + j)
        if j < n - 1: h += (p[j] + j) * (p[j] + 7) * s
    return (h & 0xFFFFFFFF) % 0xEE6B2800

def name_table(lines):
    return {jfs_hash(n): n.replace("\\", "/") for n in filter(None, map(str.strip, lines))}

def builtin_names():
    return name_table(lzma.decompress(base64.b85decode("".join(NAME_DATA.split()))).decode("latin-1").split("\n"))
