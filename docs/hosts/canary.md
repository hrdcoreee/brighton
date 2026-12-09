# standalone canary builds

run each recipe from the brighton checkout root with flutter 3.35.7. the
desktop recipes use native toolchains on the target os and architecture.
the app version comes from `app/flutter/pubspec.yaml`.

| host | artifact in `build/dist/` |
| --- | --- |
| android | `Brighton-v1.0.0-canary.apk` |
| linux | `Brighton-v1.0.0-canary.tar.gz` |
| macos | `Brighton-v1.0.0-canary.dmg` |
| windows | `Brighton-v1.0.0-canary.zip` |

keep artifacts for different architectures in separate directories. desktop
guest preparation needs python 3.11 or later on the destination machine,
using `py -3` on windows. see the [standalone console guide](flutter.md) for
firmware preparation and first launch.

## android

use jdk 17, android sdk 35, an android swift sdk configured with its
`setup-android-sdk.sh`, and the rust `aarch64-linux-android` target. set
`BRIGHTON_NDK` and `BRIGHTON_OPENSSL` as described in the
[native build guide](build.md#android-native-build). put `apksigner` and
`zipalign` from android build-tools on your path. on linux arm64, follow
the [android host tool overrides](android.md#flutter-app). the native
build's ndk must satisfy the swift sdk, and gradle can use a separate
host-native ndk. set `android.aapt2FromMavenOverride` to a compatible aapt2
in the user gradle properties. use a zipalign that runs on the build host
and supports `-P 16`.

```bash
set -euo pipefail
export PATH="$JAVA_HOME/bin:$PATH"

make android
./scripts/build_jni_android.sh
BRIGHTON_JAVA_HOME="$JAVA_HOME" ./scripts/test_android_host.sh
(
  cd app/flutter
  flutter pub get
  flutter analyze
  flutter test
  flutter build apk --debug --target-platform android-arm64
)

apk=app/flutter/build/app/outputs/flutter-apk/app-debug.apk
apksigner verify "$apk"
zipalign -c -P 16 4 "$apk"
unzip -tq "$apk"
unzip -l "$apk" 'lib/arm64-v8a/libBrighton*.so' 'assets/ios-tools.zip'
mkdir -p build/dist
cp "$apk" build/dist/Brighton-v1.0.0-canary.apk
```

the apk uses gradle's debug signature and requires android 9 or later
on arm64.

## linux

install the [linux runtime dependencies](../../linux/README.md) and the
flutter linux build dependencies, including cmake, ninja and gtk 3
development headers. use a system with egl and opengl es 3.1 for launch.

```bash
set -euo pipefail
case "$(uname -m)" in
  aarch64) arch=arm64 ;;
  x86_64) arch=x64 ;;
  *) echo 'unsupported linux architecture' >&2; exit 1 ;;
esac
mkdir -p build/dist
stage=$(mktemp -d "$PWD/build/dist/linux.XXXXXX")
name=Brighton-v1.0.0-canary

python3 -B -m linux --output "$stage/runtime"
(cd app/flutter && flutter build linux --release)
cp -a "app/flutter/build/linux/$arch/release/bundle" "$stage/$name"
mv "$stage/runtime" "$stage/$name/runtime"
test -x "$stage/$name/brighton"
test -x "$stage/$name/runtime/BrightonIOSPrep"

tar -czf "$stage/$name.tar.gz" -C "$stage" "$name"
tar -tzf "$stage/$name.tar.gz"
mv "$stage/$name.tar.gz" "build/dist/$name.tar.gz"
```

extract the archive and run `./brighton` from the extracted directory.

## macos

install xcode and rust. set `BRIGHTON_GRAPHICS` to an ANGLE sdk for the
host architecture as described in the [macos runtime guide](../../macos/README.md).

```bash
set -euo pipefail
mkdir -p build/dist
stage=$(mktemp -d "$PWD/build/dist/macos.XXXXXX")
name=Brighton-v1.0.0-canary
mkdir "$stage/image"

python3 -B -m macos --output "$stage/runtime" \
  --cc "$(xcrun --find clang)" --swift "$(xcrun --find swiftc)" \
  --graphics "${BRIGHTON_GRAPHICS:?set the path to the native angle sdk}"
(cd app/flutter && flutter build macos --release)
app="$stage/image/brighton.app"
ditto app/flutter/build/macos/Build/Products/Release/brighton.app "$app"
mv "$stage/runtime" "$app/Contents/MacOS/runtime"
lipo -verify_arch "$(uname -m)" "$app/Contents/MacOS/brighton"
lipo -verify_arch "$(uname -m)" "$app/Contents/MacOS/runtime/brighton-desktop"
codesign --force --sign - \
  --entitlements app/flutter/macos/Runner/Release.entitlements "$app"
codesign --verify --deep --strict "$app"

hdiutil create -volname "$name" -srcfolder "$stage/image" -format UDZO "$stage/$name.dmg"
hdiutil verify "$stage/$name.dmg"
mv "$stage/$name.dmg" "build/dist/$name.dmg"
```

the dmg contains an ad hoc signed app for local testing. developer id
distribution requires signing and notarization.

## windows

use native developer powershell 7.4 or newer. install the
[windows runtime dependencies](../../windows/README.md) and visual studio
with the desktop development with c++ workload. set `BRIGHTON_GRAPHICS`
and `BRIGHTON_ZLIB` to the native ANGLE and zlib sdks.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$arch = switch ([System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture) {
    'Arm64' { 'arm64' }
    'X64' { 'x64' }
    default { throw 'unsupported windows architecture' }
}
if (-not $env:BRIGHTON_GRAPHICS -or -not $env:BRIGHTON_ZLIB) {
    throw 'set BRIGHTON_GRAPHICS and BRIGHTON_ZLIB'
}
$dist = (New-Item -ItemType Directory -Force build/dist).FullName
$stage = (New-Item -ItemType Directory (Join-Path $dist ("windows." + [guid]::NewGuid()))).FullName
$name = 'Brighton-v1.0.0-canary'
$runtime = Join-Path $stage 'runtime'

py -3 -B -m windows --output $runtime --graphics $env:BRIGHTON_GRAPHICS --zlib $env:BRIGHTON_ZLIB
Push-Location app/flutter
try {
    flutter build windows --release
} finally {
    Pop-Location
}

$bundle = Join-Path $stage $name
Copy-Item -LiteralPath "app/flutter/build/windows/$arch/runner/Release" -Destination $bundle -Recurse
Move-Item -LiteralPath $runtime -Destination (Join-Path $bundle 'runtime')
foreach ($path in @('brighton.exe', 'flutter_windows.dll', 'runtime/brighton-desktop.exe')) {
    if (-not (Test-Path -LiteralPath (Join-Path $bundle $path) -PathType Leaf)) {
        throw "missing bundle file: $path"
    }
}

$zip = Join-Path $stage "$name.zip"
Compress-Archive -LiteralPath $bundle -DestinationPath $zip
tar.exe -tf $zip
Move-Item -LiteralPath $zip -Destination (Join-Path $dist "$name.zip") -Force
```

extract the entire zip and run `brighton.exe` from the extracted directory.
