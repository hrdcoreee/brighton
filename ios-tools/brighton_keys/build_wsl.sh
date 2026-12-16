#!/bin/bash
# builds brighton_keys with a Theos toolchain (WSL) and signs it the way iOS 6 accepts
set -e
cd "$(dirname "$0")"
T=${THEOS:-$HOME/theos}/toolchain/linux/iphone/bin
SDK=$(ls -d ${THEOS:-$HOME/theos}/sdks/iPhoneOS10.3.sdk)
"$T/clang" -target armv7-apple-ios6.0 -miphoneos-version-min=6.0 -isysroot "$SDK" -marm -Os -Wall \
  -nostartfiles -Wl,-e,_main -Wl,-headerpad,0x1000 -framework CoreFoundation -lobjc brighton_keys.c -o brighton_keys.unsigned
"$T/codesign_allocate" -i brighton_keys.unsigned -a armv7 4096 -o brighton_keys.bin
python3 ../keybag_bootstrap/legacy_adhoc_sign.py brighton_keys.bin dev.brighton.keys entitlements.plist
file brighton_keys.bin 2>/dev/null || true
"$T/otool" -l brighton_keys.bin | grep -A2 "LC_MAIN\|LC_VERSION_MIN\|cmd LC_LOAD_DYLIB" | head -30 || true
echo BUILD-OK
