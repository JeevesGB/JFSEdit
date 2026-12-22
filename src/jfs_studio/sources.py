"""Where files come from: an extracted folder or a .jfs archive."""
import os, struct, zlib


class Folder:
    def __init__(self, root):
        self.path = root
        self.files = {os.path.relpath(os.path.join(r, f), root).replace("\\", "/"): os.path.join(r, f)
                      for r, _, fs in os.walk(root) for f in fs}
    def size(self, n): return os.path.getsize(self.files[n])
    def read(self, n):
        with open(self.files[n], "rb") as f: return f.read()
    def write(self, n, data): replace_file(self.files[n], data)

class Archive:
    def __init__(self, path, names):
        self.path, self.new = path, {}
        with open(path + "hdr", "rb") as f: h = f.read()
        self.entries, self.files = [], {}
        for i in range(struct.unpack_from("<I", h)[0]):
            e = list(struct.unpack_from("<6I", h, 4 + i * 24)); self.entries.append(e)
            self.files[names.get(e[0], f"__Unknown/{e[0]:08X}")] = i
    def size(self, n): return len(self.new[n]) if n in self.new else self.entries[self.files[n]][3]
    def raw(self, f, e):
        f.seek(e[1]); return f.read(e[2] if e[5] == 1 else e[3])
    def read(self, n):
        if n in self.new: return self.new[n]
        e = self.entries[self.files[n]]
        with open(self.path, "rb") as f: d = self.raw(f, e)
        return zlib.decompress(d) if e[5] == 1 else d
    def write(self, n, data):          # rebuild; untouched entries are copied byte for byte
        self.new[n] = data
        names = {i: k for k, i in self.files.items()}
        out, rows = bytearray(), []
        with open(self.path, "rb") as f:
            for i, old in enumerate(self.entries):
                e = list(old)
                if names.get(i) in self.new:
                    d = self.new[names[i]]; e[3] = len(d)
                    blob = zlib.compress(d, min(e[4], 9)) if e[5] == 1 else d; e[2] = len(blob)
                else: blob = self.raw(f, old)
                e[1] = len(out); out += blob; rows.append(e)
        hdr = struct.pack("<I", len(rows)) + b"".join(struct.pack("<6I", *e) for e in rows)
        replace_file(self.path, bytes(out)); replace_file(self.path + "hdr", hdr)
        self.entries, self.new = rows, {}

def replace_file(path, data):
    if os.path.exists(path) and not os.path.exists(path + ".bak"):
        with open(path, "rb") as a, open(path + ".bak", "wb") as b: b.write(a.read())
    with open(path + ".tmp", "wb") as f: f.write(data)
    os.replace(path + ".tmp", path)
