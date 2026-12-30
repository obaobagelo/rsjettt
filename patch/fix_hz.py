"""Refresh Rate: tampilkan pilihan Hz perangkat dan status yang jujur."""
import re, sys, pathlib

path = next(pathlib.Path(sys.argv[1]).glob("smali*/com/jettspace/gamespace/PanelService.smali"))
src = path.read_text()
P = "Lcom/jettspace/gamespace/PanelService;"
H = "Lcom/jettspace/gamespace/HzPicker;"

src, n = re.subn(r"\.method [^\n]*nextHz\(\)V\n.*?\.end method", lambda m: f""".method private nextHz()V
    .locals 1
    invoke-virtual {{p0}}, {P}->closePanel()V
    iget v0, p0, {P}->hzChoice:I
    invoke-static {{p0, v0, p0}}, {H}->show(Landroid/content/Context;ILjava/util/function/IntConsumer;)V
    return-void
.end method""", src, flags=re.S)
assert n == 1

# Tombol hanya menyala bila layar benar-benar memakai Hz yang dipilih.
# Kasus ke-1 pada active(I) adalah tombol Refresh Rate.
block = re.search(r"\.method [^\n]*active\(I\)Z\n.*?\.end method", src, flags=re.S).group(0)
table = re.search(r"\.packed-switch 0x0\n(.*?)\.end packed-switch", block, flags=re.S).group(1).split()
label = table[1]
start = block.index(f"\n    {label}\n") + len(label) + 6
new = block[:start] + f"""    iget v2, p0, {P}->hzChoice:I
    if-eqz v2, :hz_off
    invoke-static {{p0}}, {H}->actual(Landroid/content/Context;)I
    move-result v1
    if-ne v1, v2, :hz_off
    return v0
    :hz_off
    const/4 v1, 0x0
    return v1
""" + block[start:]
src = src.replace(block, new)

# Menerima pilihan dari HzPicker.
src, n = re.subn(r"(\.super Landroid/app/Service;\n)", r"\1\n.implements Ljava/util/function/IntConsumer;\n", src)
assert n == 1
src += f"""

.method public accept(I)V
    .locals 1
    invoke-static {{p0, p1}}, {H}->find(Landroid/content/Context;I)Landroid/view/Display$Mode;
    move-result-object v0
    invoke-direct {{p0, v0}}, {P}->useMode(Landroid/view/Display$Mode;)V
    if-nez v0, :asked
    const-string v0, "Refresh rate otomatis"
    goto :say
    :asked
    const-string v0, "Refresh rate diminta, hasilnya diperiksa"
    :say
    iput-object v0, p0, {P}->status:Ljava/lang/String;
    return-void
.end method
"""

call = "invoke-super {p0}, Landroid/app/Service;->onDestroy()V"
assert src.count(call) == 1
src = src.replace(call, f"invoke-static {{}}, {H}->close()V\n\n    " + call)
path.write_text(src)
print("OK")
