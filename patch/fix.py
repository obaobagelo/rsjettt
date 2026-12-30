"""Perbaikan v2.9.2: Turbo Mode dan Hemat Baterai berdiri sendiri-sendiri."""
import re, sys, pathlib

path = next(pathlib.Path(sys.argv[1]).glob("smali*/com/jettspace/gamespace/PanelService.smali"))
src = path.read_text()
P = "Lcom/jettspace/gamespace/PanelService;"


def replace(signature, body):
    global src
    pattern = r"\.method [^\n]*" + re.escape(signature) + r"\n.*?\.end method"
    src, n = re.subn(pattern, lambda m: body.strip(), src, flags=re.S)
    assert n == 1, signature


def save(key, reg):
    return f"""
    iget-object v0, p0, {P}->prefs:Landroid/content/SharedPreferences;
    invoke-interface {{v0}}, Landroid/content/SharedPreferences;->edit()Landroid/content/SharedPreferences$Editor;
    move-result-object v0
    const-string v1, "{key}"
    invoke-interface {{v0, v1, {reg}}}, Landroid/content/SharedPreferences$Editor;->putBoolean(Ljava/lang/String;Z)Landroid/content/SharedPreferences$Editor;
    move-result-object v0
    invoke-interface {{v0}}, Landroid/content/SharedPreferences$Editor;->apply()V
"""


replace("setEco(Z)V", f"""
.method private setEco(Z)V
    .locals 3
    iput-boolean p1, p0, {P}->eco:Z
    {save("eco_on", "p1")}
    invoke-direct {{p0}}, {P}->applyHz()V

    const v0, 0x3f19999a
    if-eqz p1, :keep
    const v0, 0x3e99999a
    :keep
    iput v0, p0, {P}->light:F
    if-nez p1, :set
    const/high16 v0, -0x40800000
    :set
    iget-object v1, p0, {P}->bubbleLp:Landroid/view/WindowManager$LayoutParams;
    iput v0, v1, Landroid/view/WindowManager$LayoutParams;->screenBrightness:F
    invoke-direct {{p0}}, {P}->updateBubble()V

    iget-boolean v1, p0, {P}->turbo:Z
    if-eqz p1, :off
    const-string v0, "Hemat: layar diredupkan, Hz rendah diminta"
    if-eqz v1, :done
    const-string v0, "Turbo + Hemat ON. Layar diredupkan, Hz ikut Turbo"
    goto :done
    :off
    const-string v0, "Mode hemat mati"
    if-eqz v1, :done
    const-string v0, "Hemat mati, Turbo tetap ON"
    :done
    iput-object v0, p0, {P}->status:Ljava/lang/String;
    return-void
.end method
""")

replace("setTurbo(Z)V", f"""
.method private setTurbo(Z)V
    .locals 3
    iput-boolean p1, p0, {P}->turbo:Z
    {save("turbo_on", "p1")}
    invoke-direct {{p0}}, {P}->applyHz()V

    # Turbo hanya membuka blokir notifikasi yang ia nyalakan sendiri.
    if-eqz p1, :turn_off
    invoke-direct {{p0}}, {P}->blocking()Z
    move-result v0
    if-nez v0, :kill
    const/4 v0, 0x1
    invoke-direct {{p0, v0}}, {P}->block(Z)Z
    move-result v2
    {save("turbo_block", "v2")}
    :kill
    invoke-static {{}}, Lcom/jettspace/gamespace/MainActivity;->canKill()Z
    move-result v0
    if-eqz v0, :message
    invoke-direct {{p0}}, {P}->cleanRam()V
    goto :message

    :turn_off
    iget-object v0, p0, {P}->prefs:Landroid/content/SharedPreferences;
    const-string v1, "turbo_block"
    const/4 v2, 0x0
    invoke-interface {{v0, v1, v2}}, Landroid/content/SharedPreferences;->getBoolean(Ljava/lang/String;Z)Z
    move-result v0
    if-eqz v0, :message
    invoke-direct {{p0, v2}}, {P}->block(Z)Z
    {save("turbo_block", "v2")}

    :message
    iget-boolean v1, p0, {P}->eco:Z
    if-eqz p1, :off_text
    const-string v0, "Turbo: Hz tertinggi diminta"
    if-eqz v1, :done
    const-string v0, "Turbo + Hemat ON. Layar diredupkan, Hz ikut Turbo"
    goto :done
    :off_text
    const-string v0, "Turbo mati"
    if-eqz v1, :done
    const-string v0, "Turbo mati, Hemat tetap ON"
    :done
    iput-object v0, p0, {P}->status:Ljava/lang/String;
    return-void
.end method
""")

# Satu layar hanya punya satu refresh rate: Turbo diutamakan, Hemat dipakai bila Turbo mati.
src += f"""

.method private applyHz()V
    .locals 4
    invoke-direct {{p0}}, {P}->modes()Ljava/util/ArrayList;
    move-result-object v0
    const/4 v1, 0x0
    invoke-virtual {{v0}}, Ljava/util/ArrayList;->size()I
    move-result v2
    const/4 v3, 0x1
    if-le v2, v3, :use
    iget-boolean v3, p0, {P}->turbo:Z
    if-eqz v3, :eco
    add-int/lit8 v2, v2, -0x1
    goto :pick
    :eco
    iget-boolean v3, p0, {P}->eco:Z
    if-eqz v3, :use
    const/4 v2, 0x0
    :pick
    invoke-virtual {{v0, v2}}, Ljava/util/ArrayList;->get(I)Ljava/lang/Object;
    move-result-object v1
    check-cast v1, Landroid/view/Display$Mode;
    :use
    invoke-direct {{p0, v1}}, {P}->useMode(Landroid/view/Display$Mode;)V
    return-void
.end method

.method private restoreModes()V
    .locals 4
    iget-object v0, p0, {P}->prefs:Landroid/content/SharedPreferences;
    const-string v1, "eco_on"
    const/4 v2, 0x0
    invoke-interface {{v0, v1, v2}}, Landroid/content/SharedPreferences;->getBoolean(Ljava/lang/String;Z)Z
    move-result v3
    const-string v1, "turbo_on"
    invoke-interface {{v0, v1, v2}}, Landroid/content/SharedPreferences;->getBoolean(Ljava/lang/String;Z)Z
    move-result v2
    if-eqz v3, :turbo
    invoke-direct {{p0, v3}}, {P}->setEco(Z)V
    :turbo
    if-eqz v2, :done
    invoke-direct {{p0, v2}}, {P}->setTurbo(Z)V
    :done
    return-void
.end method
"""

# Pulihkan status masing-masing setelah panel dibuat.
call = f"invoke-direct {{p0}}, {P}->build()V"
assert src.count(call) == 1
src = src.replace(call, call + f"\n\n    invoke-direct {{p0}}, {P}->restoreModes()V")
path.write_text(src)
print("OK")
