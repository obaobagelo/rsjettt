#!/bin/bash
P=com.jettspace.gamespace
mkdir -p shots
adb root; adb wait-for-device; sleep 3
adb install JettSpace-v2.9.6.apk
adb shell pm grant $P android.permission.POST_NOTIFICATIONS
adb shell appops set $P SYSTEM_ALERT_WINDOW allow
adb shell appops set $P WRITE_SETTINGS allow
adb shell cmd notification allow_dnd $P
adb shell settings put system accelerometer_rotation 0
adb shell settings put system user_rotation 1
adb shell settings put secure immersive_mode_confirmations confirmed
sleep 45
adb logcat -c
shot() { sleep 3; adb exec-out screencap -p > shots/$1.png; adb shell cat /data/data/$P/shared_prefs/jett.xml > shots/$1.xml 2>&1; }
adb shell am start -n $P/.MainActivity; shot 01-app
adb shell am start -a android.intent.action.MAIN -c android.intent.category.HOME; sleep 2
adb shell am start-foreground-service -n $P/.PanelService; shot 02-bubble
[ -f patch/taps.sh ] && . patch/taps.sh
adb logcat -d | grep -E "AndroidRuntime|VerifyError|FATAL|ANR in|Reason:|CPU usage" > shots/crash.txt
# Verifikasi semua kelas aplikasi oleh Android.
adb shell cmd package compile -m verify -f $P
adb logcat -d | grep -iE "Verification error|Verifier rejected|VerifyError|failed to verify|FATAL EXCEPTION" > shots/bad.txt
if [ ! -s shots/bad.txt ] && ! adb shell dumpsys package $P | grep -q NotifService && adb shell dumpsys activity services $P | grep -q PanelService; then echo LOLOS > shots/result.txt; else echo GAGAL > shots/result.txt; cat shots/bad.txt; fi
true
