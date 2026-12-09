# brighton

<p align="center">
  <img src="docs/banner.png" alt="Brighton emulates iOS 6.1.6, iOS 5.1.1 and iPhone OS 3.1.1 on ARMv7, with a host GPU OpenGL ES driver. Available for Windows, macOS, Linux and Android. Shown with the iOS 6.1.6 home screen.">
</p>

the main guest is ios 6.1.6 (10B500), armv7. open the screen, buttons and ssh terminal in meow.

## start

from the brighton checkout:

```bash
export MEOW_BRIGHTON_ROOT="$PWD"
cargo run --manifest-path ../tools/meow/gui/Cargo.toml --release --locked -- --brighton
```

to set the source in meow, open **Settings → Brighton → Source** and pick the checkout.

on linux, meow builds the runtime on first launch. if swift is outside `PATH`, set `BRIGHTON_SWIFT` to the path to `swift`.

choose **Install iOS 6 with Cydia** to prepare a disk from the original ipsw. **Stop** saves the disk for the next run.

## standalone app

[flutter](docs/hosts/flutter.md) opens a separate console on desktop and android.
see [standalone canary builds](docs/hosts/canary.md) for packaging on each host.

## what goes where

- `engine/` and `core/` hold the armv7 cpu, memory, graphics, network and disk preparation.
- `tools/desktop/` runs the desktop guest. `tools/ios-prep/` and `tools/disk-tool/` prepare and edit disks.
- [flutter](app/flutter/README.md) runs the desktop console and the android app.
- [android](docs/hosts/android.md) builds the aar with guest sessions, surfaces, audio, ssh and disk preparation.
- [linux](linux/README.md), [macos](macos/README.md) and [windows](windows/README.md) build the desktop runtime and stage its libraries.
- `ios-tools/` runs inside the guest.
- `tests/` covers the engine, abi and guest tools.

[start with the docs](docs/README.md)
