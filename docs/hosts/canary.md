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

## github actions

the canary workflow runs on pull requests, pushes to main and manual
dispatch. github hosts the linux x64, windows x64, macos arm64 and android
arm64 builds. each job uploads its package to the run.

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

`bash scripts/canary_android.sh`

the apk uses gradle's debug signature and requires android 9 or later
on arm64.

## linux

install the [linux runtime dependencies](../../linux/README.md) and the
flutter linux build dependencies, including cmake, ninja and gtk 3
development headers. use a system with egl and opengl es 3.1 for launch.

`bash scripts/canary_linux.sh`

extract the archive and run `./brighton` from the extracted directory.

## macos

install xcode and rust. set `BRIGHTON_GRAPHICS` to an ANGLE sdk for the
host architecture as described in the [macos runtime guide](../../macos/README.md).

`bash scripts/canary_macos.sh`

the dmg contains an ad hoc signed app for local testing. developer id
distribution requires signing and notarization.

## windows

use native developer powershell 7.4 or newer. install the
[windows runtime dependencies](../../windows/README.md) and visual studio
with the desktop development with c++ workload. set `BRIGHTON_GRAPHICS`
and `BRIGHTON_ZLIB` to the native ANGLE and zlib sdks.

`pwsh -File scripts/canary_windows.ps1`

extract the entire zip and run `brighton.exe` from the extracted directory.
