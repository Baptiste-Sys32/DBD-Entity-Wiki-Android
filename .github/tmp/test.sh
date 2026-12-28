set -e
java -jar /tmp/bt.jar install-apks --apks=/tmp/app.apks
adb shell monkey -p com.theentity.wiki -c android.intent.category.LAUNCHER 1
sleep 25
PID=$(adb shell pidof com.theentity.wiki | tr -d '\r')
adb forward tcp:9333 localabstract:webview_devtools_remote_$PID
node .github/tmp/drive.js
