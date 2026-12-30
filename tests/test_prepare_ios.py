import hashlib
import io
import pathlib
import sys
import tempfile
import unittest
import zipfile
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import prepare_ios


class Response(io.BytesIO):
    def geturl(self):
        return 'https://secure-appldnld.apple.com/fixture.ipsw'


class DesktopPreparationTests(unittest.TestCase):
    def test_verified_firmware_is_cached_and_disk_committed_after_prepare(self):
        payload = b'fixture firmware'
        sha256 = hashlib.sha256(payload).hexdigest()
        firmware = ('iPod3,1', 'n18ap', '', '', '', len(payload), sha256, 'fixture.ipsw')
        with tempfile.TemporaryDirectory() as loc:
            root = pathlib.Path(loc)
            guest = root / '7C145'
            cache = root / 'firmware'

            destinations = iter([guest, root / 'second'])

            def prepare(ipsw, executable, resources, staged):
                self.assertEqual(ipsw.read_bytes(), payload)
                self.assertFalse(next(destinations).exists())
                staged.mkdir()
                (staged / 'disk.hfs').write_bytes(b'disk')

            with patch.dict(prepare_ios.FIRMWARES, {'7C145': firmware}), \
                 patch.object(prepare_ios.urllib.request, 'urlopen', return_value=Response(payload)) as fetch, \
                 patch.object(prepare_ios, 'prepare', side_effect=prepare):
                prepare_ios.download('7C145', guest, cache, None, None)
                prepare_ios.download('7C145', root / 'second', cache, None, None)
                fetch.assert_called_once()
            self.assertEqual((guest / 'disk.hfs').read_bytes(), b'disk')

    def test_rejects_mismatched_firmware_before_publishing(self):
        firmware = ('iPod3,1', 'n18ap', '', '', '', 3, '0' * 64, 'fixture.ipsw')
        with tempfile.TemporaryDirectory() as loc:
            root = pathlib.Path(loc)
            with patch.dict(prepare_ios.FIRMWARES, {'7C145': firmware}), \
                 patch.object(prepare_ios.urllib.request, 'urlopen', return_value=Response(b'bad')), \
                 patch.object(prepare_ios, 'prepare') as prepare:
                with self.assertRaisesRegex(ValueError, 'SHA-256'):
                    prepare_ios.download('7C145', root / 'guest', root / 'cache', None, None)
                prepare.assert_not_called()
            self.assertFalse((root / 'cache' / '7C145.ipsw').exists())

    def test_download_forwards_disk_gib_to_prepare(self):
        payload = b'fixture firmware'
        sha256 = hashlib.sha256(payload).hexdigest()
        firmware = ('iPod3,1', 'n18ap', '', '', '', len(payload), sha256, 'fixture.ipsw')
        with tempfile.TemporaryDirectory() as loc:
            root = pathlib.Path(loc)

            def fake_prepare(ipsw, executable, resources, staged, disk_gib=None):
                staged.mkdir()
                (staged / 'disk.hfs').write_bytes(b'disk')

            with patch.dict(prepare_ios.FIRMWARES, {'7C145': firmware}), \
                 patch.object(prepare_ios.urllib.request, 'urlopen', return_value=Response(payload)), \
                 patch.object(prepare_ios, 'prepare', side_effect=fake_prepare) as prepare:
                prepare_ios.download('7C145', root / 'guest', root / 'cache', None, None, disk_gib=8)
                prepare.assert_called_once()
                self.assertEqual(prepare.call_args.kwargs, {'disk_gib': 8})

    def test_prepare_passes_optional_disk_gib_to_executable(self):
        with tempfile.TemporaryDirectory() as loc:
            root = pathlib.Path(loc)
            ipsw = root / 'fixture.ipsw'
            with zipfile.ZipFile(ipsw, 'w') as archive:
                archive.writestr('kernel', b'k')
                archive.writestr('Firmware/all_flash/all_flash.n18ap.production/DeviceTree.n18ap.img3', b't')
                archive.writestr('root.dmg', b'r')
                archive.writestr('Firmware/all_flash/all_flash.n18ap.production/logo.img3', b'l')
            digest = hashlib.sha256(ipsw.read_bytes()).hexdigest()
            firmware = ('iPod3,1', 'n18ap', 'kernel', 'root.dmg', 'logo.img3', ipsw.stat().st_size, digest, 'fixture.ipsw')
            executable = root / 'BrightonIOSPrep'
            resources = root / 'resources'
            commands = []

            def fake_run(command, check):
                self.assertTrue(check)
                commands.append(command)
                out = pathlib.Path(command[3])
                out.mkdir()
                for name in ('kernel.macho', 'tree.bin', 'disk.hfs'):
                    (out / name).write_bytes(b'ok')

            with patch.dict(prepare_ios.FIRMWARES, {'7C145': firmware}), \
                 patch.object(prepare_ios, 'stage_cydia'), \
                 patch.object(prepare_ios.subprocess, 'run', side_effect=fake_run):
                prepare_ios.prepare(ipsw, executable, resources, root / 'out-default')
                prepare_ios.prepare(ipsw, executable, resources, root / 'out-8', disk_gib=8)

            self.assertEqual(len(commands[0]), 6)
            self.assertEqual(commands[0][5], 'iPod3,1')
            self.assertEqual(len(commands[1]), 7)
            self.assertEqual(commands[1][5:], ['iPod3,1', '8'])

    def test_rejects_invalid_disk_gib(self):
        with tempfile.TemporaryDirectory() as loc:
            root = pathlib.Path(loc)
            for value in (0, 17, True):
                with self.assertRaisesRegex(ValueError, '1 and 16 GiB'):
                    prepare_ios.prepare(root / 'missing.ipsw', root / 'prep', root / 'res', root / 'out', disk_gib=value)
                with self.assertRaisesRegex(ValueError, '1 and 16 GiB'):
                    prepare_ios.download('7C145', root / 'out', root / 'cache', root / 'prep', root / 'res', disk_gib=value)
