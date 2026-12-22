"""Decoding and encoding of the file types found in archives."""
import re, struct


MAGIC = b"\2\2\2\2"
NUM = re.compile(r"[-+]?(\d+(\.\d*)?([eE][-+]?\d+)?|inf|nan)$|f:[0-9A-Fa-f]{8}$")
TOK = re.compile(r'"(?:\\.|[^"\\])*"|\S+')

def fmt_float(raw):
    v = struct.unpack("<f", raw)[0]
    for p in range(6, 10):
        s = f"{v:.{p}g}"
        if struct.pack("<f", float(s)) == raw:
            return s if any(c in s for c in ".en") else s + ".0"
    return "f:" + raw[::-1].hex().upper()

def decompile(d):
    a, b = struct.unpack_from("<II", d, 4)
    types = d[a:b].split(b"\3")[0].decode("ascii")
    lines, cur, pos = [], [], b
    for t in types:
        if t == "\n":
            lines.append(" ".join(cur)); cur = []; continue
        raw = d[pos:pos+4]; pos += 4
        if t == "i": cur.append(str(struct.unpack("<i", raw)[0]))
        elif t == "f": cur.append(fmt_float(raw))
        else:
            o = struct.unpack("<I", raw)[0]
            s = d[o:d.index(0, o)].decode("latin-1")
            if not s or NUM.match(s) or '"' in s or any(c.isspace() for c in s):
                s = '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t") + '"'
            cur.append(s)
    if cur: lines.append(" ".join(cur))
    return "".join(l + "\n" for l in lines)

def compile_script(text):
    pad = lambda x: x + bytes(-len(x) % 4)
    strings, offs, types, vals = bytearray(), {}, "", []
    for n, line in enumerate(text.split("\n")[:-1] if text.endswith("\n") else text.split("\n"), 1):
        if line.count('"') and '"' in TOK.sub("", line): raise ValueError(f"Line {n}: unmatched quote")
        for w in TOK.findall(line):
            try:
                if NUM.match(w):
                    if w.startswith("f:"): types += "f"; vals.append(bytes.fromhex(w[2:])[::-1])
                    elif re.match(r"[-+]?\d+$", w): types += "i"; vals.append(struct.pack("<i", int(w)))
                    else: types += "f"; vals.append(struct.pack("<f", float(w)))
                    continue
                if w[0] == '"':
                    if len(w) < 2 or w[-1] != '"': raise ValueError("unmatched quote")
                    w = re.sub(r"\\(.)", lambda m: {"n": "\n", "r": "\r", "t": "\t"}.get(m[1], m[1]), w[1:-1])
                if w not in offs:
                    offs[w] = 12 + len(strings); strings += w.encode("latin-1") + b"\0"
                types += "s"; vals.append(struct.pack("<I", offs[w]))
            except Exception as e:
                raise ValueError(f"Line {n}: {w!r}: {e}")
        types += "\n"
    if not text: types = ""
    s, t = pad(bytes(strings)), pad(types.encode() + b"\3")
    return MAGIC + struct.pack("<II", 12+len(s), 12+len(s)+len(t)) + s + t + b"".join(vals)

def detect(d):
    try:
        if d[:4] == MAGIC: return "script", decompile(d)
        if d[:2] == b"\xff\xfe": return "utf16bom", d[2:].decode("utf-16-le")
        if len(d) > 3 and len(d) % 2 == 0 and d[1] == d[3] == 0 and d[0] and d[2]:
            return "utf16", d.decode("utf-16-le")
        head = d[:4096]
        if not any(c < 32 and c not in (9, 10, 13) for c in head): return "text", d.decode("latin-1")
    except Exception: pass
    return "binary", "\n".join(
        f"{i:08X}  {d[i:i+16].hex(' '):<47}  " + "".join(chr(c) if 32 <= c < 127 else "." for c in d[i:i+16])
        for i in range(0, min(len(d), 1 << 18), 16)) + ("\n... first 256 KB shown" if len(d) > 1 << 18 else "")

def encode(kind, text, crlf):
    if kind == "script": return compile_script(text)
    if crlf: text = text.replace("\n", "\r\n")
    if kind == "utf16bom": return b"\xff\xfe" + text.encode("utf-16-le")
    return text.encode("utf-16-le" if kind == "utf16" else "latin-1")
