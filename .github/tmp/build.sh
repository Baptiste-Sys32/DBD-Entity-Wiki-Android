set -euo pipefail
NAME=$1; mkdir -p out; OUT=$PWD/out
curl -sSLo /tmp/bt.jar https://github.com/google/bundletool/releases/download/1.18.1/bundletool-all-1.18.1.jar
# Fixed throwaway test key (public, not the Play key): both versions must share a signature for the upgrade test.
cp tools/.github/tmp/test.p12 src/the-entity-wiki/android/app/test.p12
cd src/the-entity-wiki
printf 'storeFile=test.p12\nstorePassword=testtest\nkeyAlias=test\nkeyPassword=testtest\n' > android/app/release-signing.properties
npm ci --no-audit --no-fund
npm run build:web
[ "$NAME" = old ] && rm -rf dist/dbd_images/cosmetics
npx cap sync android
# Lets the test read the WebView of a release build. Changes nothing else.
node -e 'const f="android/app/src/main/assets/capacitor.config.json",c=JSON.parse(fs.readFileSync(f));c.android={...c.android,webContentsDebuggingEnabled:true};fs.writeFileSync(f,JSON.stringify(c))'
if [ "$NAME" = old ]; then
  cd android && chmod +x gradlew && ./gradlew assembleRelease -q
  cp app/build/outputs/apk/release/app-release.apk $OUT/old.apk
else
  npm run android:prepare-release-assets
  cd android && chmod +x gradlew && ./gradlew bundleRelease -q
  B=app/build/outputs/bundle/release/app-release.aab; ls -l $B
  java -jar /tmp/bt.jar build-apks --bundle=$B --output=$OUT/new.apks --ks=app/test.p12 --ks-pass=pass:testtest --ks-key-alias=test --key-pass=pass:testtest
  java -jar /tmp/bt.jar get-size total --apks=$OUT/new.apks --modules=_ALL_
  java -jar /tmp/bt.jar dump manifest --bundle=$B | grep -E 'versionCode|versionName|targetSdk|uses-permission|allowBackup|debuggable' || true
  echo "native libs:"; unzip -l $B | grep '\.so$' || echo none
  cp /tmp/bt.jar $OUT/bt.jar
fi
