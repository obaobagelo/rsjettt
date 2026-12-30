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
# Indeks tombol Refresh Rate = 2; tombol lain tetap memakai kode asli.
src, n = re.subn(r"\.method [^\n]*active\(I\)Z\n", ".method private activeBase(I)Z\n", src)
assert n == 1
src += f"""

.method active(I)Z
    .locals 2
    const/4 v0, 0x2
    if-ne p1, v0, :other
    iget v0, p0, {P}->hzChoice:I
    invoke-static {{p0, v0}}, {H}->on(Landroid/content/Context;I)Z
    move-result v1
    return v1
    :other
    invoke-direct {{p0, p1}}, {P}->activeBase(I)Z
    move-result v1
    return v1
.end method
"""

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
