"""Hapus baris mode (Competitive..Sequence) dan panel Notifikasi beserta kodenya."""
import re, struct, sys, pathlib

root = pathlib.Path(sys.argv[1])
pkg = next(root.glob("smali*/com/jettspace/gamespace/Scene.smali")).parent
scene = pkg / "Scene.smali"
src = scene.read_text()
S = "Lcom/jettspace/gamespace/Scene;"


def method(name):
    return r"\.method [^\n]*?[ ]" + re.escape(name) + r"\([^\n]*\n.*?\.end method\n?"


def replace(name, body):
    global src
    src, n = re.subn(method(name), lambda m: body.strip() + "\n", src, flags=re.S)
    assert n == 1, name


replace("show", f"""
.method private show()V
    .locals 4
    invoke-virtual {{p0}}, {S}->removeAllViews()V
    iget-object v0, p0, {S}->console:Landroid/view/View;
    new-instance v1, Landroid/widget/LinearLayout$LayoutParams;
    iget v2, p0, {S}->cw:I
    iget v3, p0, {S}->ch:I
    invoke-direct {{v1, v2, v3}}, Landroid/widget/LinearLayout$LayoutParams;-><init>(II)V
    invoke-virtual {{p0, v0, v1}}, {S}->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V
    return-void
.end method
""")

# Tanpa pilihan mode, bar monitor selalu menampilkan semua indikator.
replace("text", """
.method static text(Landroid/content/Context;[Ljava/lang/String;)Ljava/lang/String;
    .locals 1
    const-string v0, "  |  "
    invoke-static {v0, p1}, Landroid/text/TextUtils;->join(Ljava/lang/CharSequence;[Ljava/lang/Object;)Ljava/lang/String;
    move-result-object v0
    return-object v0
.end method
""")

for name in ["center", "change", "chip", "line", "row", "sequences", "snapshot", "use",
             "access$000", "access$100", "access$200", "access$300", "access$400", "access$402"]:
    src, n = re.subn(method(name), "", src, flags=re.S)
    assert n == 1, name
scene.write_text(src)

removed = list(pkg.glob("Scene$*.smali")) + list(pkg.glob("NotifCenter*.smali")) + list(pkg.glob("NotifService*.smali"))
for f in removed:
    f.unlink()
for f in root.glob("smali*/**/*.smali"):
    left = re.findall(r"Lcom/jettspace/gamespace/(?:NotifCenter|NotifService|Scene\$\d)[^;]*;->", f.read_text())
    assert not left, (f.name, left)

# Buang layanan pendengar notifikasi dari manifest (format biner Android).
mf = root / "AndroidManifest.xml"
data = bytearray(mf.read_bytes())
strings, chunks, off = [], [], 8
while off < len(data):
    kind, head, size = struct.unpack_from("<HHI", data, off)
    if kind == 0x0001:
        count, _, flags, start = struct.unpack_from("<IIII", data, off + 8)
        for i in range(count):
            p = off + start + struct.unpack_from("<I", data, off + head + 4 * i)[0]
            if flags & 0x100:
                p += 2 if data[p] & 0x80 else 1
                n = data[p]
                p += 1
                if n & 0x80:
                    n = (n & 0x7F) << 8 | data[p]
                    p += 1
                strings.append(data[p:p + n].decode("utf-8", "replace"))
            else:
                n = struct.unpack_from("<H", data, p)[0]
                strings.append(data[p + 2:p + 2 + 2 * n].decode("utf-16le"))
    chunks.append((off, kind, size))
    off += size

begin = end = None
for off, kind, size in chunks:
    if kind == 0x0102 and begin is None and strings[struct.unpack_from("<I", data, off + 20)[0]] == "service":
        attr_start, attr_size, attr_count = struct.unpack_from("<HHH", data, off + 24)
        for i in range(attr_count):
            raw = struct.unpack_from("<i", data, off + 16 + attr_start + i * attr_size + 8)[0]
            if raw >= 0 and strings[raw].endswith("NotifService"):
                begin = off
    elif kind == 0x0103 and begin is not None and strings[struct.unpack_from("<I", data, off + 20)[0]] == "service":
        end = off + size
        break
assert begin and end
del data[begin:end]
struct.pack_into("<I", data, 4, len(data))
mf.write_bytes(data)
print("OK", len(removed), "kelas dihapus")
