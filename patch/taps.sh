# Aplikasi Pengaturan dipakai sebagai pengganti game (landscape).
adb shell am force-stop $P; sleep 2
adb shell am start -a android.settings.SETTINGS; sleep 8
adb shell am start-foreground-service -n $P/.PanelService; sleep 8; shot 03-bubble-landscape
adb shell input tap 66 215; sleep 4; shot 04-panel
