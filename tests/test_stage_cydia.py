import hashlib
import io
import json
import pathlib
import sys
import tempfile
import unittest
import urllib.error
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import stage_cydia


class PackageDownloadTests(unittest.TestCase):
    data = b'package bytes'
    package = {
        'filename': 'sample.deb',
        'url': 'https://apt.saurik.com/sample.deb',
        'size': len(data),
        'sha256': hashlib.sha256(data).hexdigest(),
    }

    def test_reset_during_connect_and_read(self):
        body = io.BytesIO()
        with patch.object(body, 'read', side_effect=ConnectionResetError):
            with patch.object(stage_cydia.urllib.request, 'urlopen', side_effect=[
                urllib.error.URLError(ConnectionResetError()), body, io.BytesIO(self.data),
            ]) as open_url:
                self.assertEqual(stage_cydia.download_package(self.package), self.data)
        self.assertEqual(open_url.call_count, 3)

    def test_retry_limit_reports_package(self):
        with patch.object(stage_cydia.urllib.request, 'urlopen',
                          side_effect=ConnectionResetError('connection reset')) as open_url:
            with self.assertRaisesRegex(RuntimeError, r'sample\.deb: connection reset'):
                stage_cydia.download_package(self.package)
        self.assertEqual(open_url.call_count, 3)

    def test_corrupt_content_is_rejected(self):
        with patch.object(stage_cydia.urllib.request, 'urlopen',
                          return_value=io.BytesIO(b'x' * len(self.data))) as open_url:
            with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
                stage_cydia.download_package(self.package)
        self.assertEqual(open_url.call_count, 1)

    def test_short_body_is_retried(self):
        with patch.object(stage_cydia.urllib.request, 'urlopen', side_effect=[
            io.BytesIO(self.data[:-1]), io.BytesIO(self.data),
        ]) as open_url:
            self.assertEqual(stage_cydia.download_package(self.package), self.data)
        self.assertEqual(open_url.call_count, 2)

    def test_bootstrap_script_normalizes_crlf_to_lf(self):
        with tempfile.TemporaryDirectory() as loc:
            root = pathlib.Path(loc)
            cydia = root / 'ios-tools' / 'cydia'
            cydia.mkdir(parents=True)
            (cydia / 'packages.json').write_text('[]', encoding='utf-8')
            (cydia / 'bootstrap.sh').write_bytes(b'#!/bin/bash\r\nset -euo pipefail\r\n')
            output = root / 'stage'
            with patch.object(stage_cydia, 'ROOT', root):
                stage_cydia.stage(output, root / 'cache')
            manifest = json.loads((output / 'manifest.json').read_text(encoding='utf-8'))
            entry = next(item for item in manifest if item['path'] == '/usr/libexec/brighton-cydia/bootstrap')
            staged = (output / entry['source']).read_bytes()
            self.assertNotIn(b'\r', staged)
            self.assertEqual(staged, b'#!/bin/bash\nset -euo pipefail\n')
