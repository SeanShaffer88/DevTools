import importlib.util
import io
import json
from pathlib import Path
import shutil
import struct
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
DIRECTORY = ROOT / 'development/container-images'
SPEC = importlib.util.spec_from_file_location('oci_fixture', DIRECTORY / 'oci_fixture.py')
oci = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(oci)


class OciFixtureTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.layout = self.root / 'layout'
        shutil.copytree(DIRECTORY / 'layout', self.layout)

    def test_checked_layout_and_reproducible_rebuild(self):
        result, elf, layer = oci.verify(self.layout)
        self.assertTrue(result['valid'])
        self.assertEqual(('linux', 'amd64'), (result['os'], result['architecture']))
        self.assertTrue(result['elf']['static'])
        self.assertEqual(3, result['blobCount'])
        source = self.root / 'hello'
        source.write_bytes(elf)
        destination = self.root / 'rebuilt'
        oci.build(source, destination)
        for path in self.layout.rglob('*'):
            if path.is_file():
                self.assertEqual(path.read_bytes(), (destination / path.relative_to(self.layout)).read_bytes())
        with tarfile.open(fileobj=io.BytesIO(layer), mode='r:') as archive:
            self.assertEqual(['hello', 'licenses', 'licenses/DevTools-LICENSE.txt'], archive.getnames())

    def test_existing_destination_is_preserved(self):
        source = self.root / 'hello'
        source.write_bytes(oci.verify(self.layout)[1])
        before = (self.layout / 'index.json').read_bytes()
        with self.assertRaises(oci.Invalid):
            oci.build(source, self.layout)
        self.assertEqual(before, (self.layout / 'index.json').read_bytes())

    def test_digest_size_missing_blob_and_path_escape_rejected(self):
        for failure in ('digest', 'size', 'missing', 'traversal'):
            layout = self.root / failure
            shutil.copytree(self.layout, layout)
            index = json.loads((layout / 'index.json').read_text())
            item = index['manifests'][0]
            blob = layout / 'blobs/sha256' / item['digest'].split(':')[1]
            if failure == 'digest':
                blob.write_bytes(blob.read_bytes()[:-1] + b' ')
            elif failure == 'size': item['size'] += 1
            elif failure == 'missing': blob.unlink()
            else: item['digest'] = 'sha256:../../outside'
            (layout / 'index.json').write_text(json.dumps(index), encoding='utf-8')
            with self.assertRaises(oci.Invalid, msg=failure): oci.verify(layout)

    def test_valid_digests_do_not_allow_escaping_tar_paths(self):
        output = io.BytesIO()
        with tarfile.open(fileobj=output, mode='w', format=tarfile.USTAR_FORMAT) as archive:
            entry = tarfile.TarInfo('../host-write')
            entry.size = 1
            archive.addfile(entry, io.BytesIO(b'x'))
        elf = oci.verify(self.layout)[1]
        with patch.object(oci, 'make_layer', return_value=output.getvalue()):
            files = oci.layout_files(elf)
        bad = self.root / 'bad-tar'
        for name, data in files.items():
            path = bad / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        with self.assertRaises(oci.Invalid): oci.verify(bad)
        self.assertFalse((self.root / 'host-write').exists())

    def test_wrong_elf_architecture_or_interpreter_rejected(self):
        elf = bytearray(oci.verify(self.layout)[1])
        wrong = bytearray(elf)
        struct.pack_into('<H', wrong, 18, 183)
        with self.assertRaises(oci.Invalid): oci.inspect_elf(wrong)
        wrong = bytearray(elf)
        phoff = struct.unpack_from('<Q', wrong, 32)[0]
        struct.pack_into('<I', wrong, phoff, 3)
        with self.assertRaises(oci.Invalid): oci.inspect_elf(wrong)

    def test_network_layout_is_refused_before_filesystem_access(self):
        with patch.object(Path, 'lstat', side_effect=AssertionError('Unexpected filesystem access')):
            with self.assertRaises(oci.Invalid): oci.verify(Path('//example.invalid/share/layout'))

    def test_device_stream_and_windows_alias_outputs_refused_before_access(self):
        for name in ('NUL.tar', 'CON', 'COM1.txt', 'COM\u00b9.txt', 'NUL .tar', 'output.', 'output ', 'file:stream'):
            with patch.object(Path, 'exists', side_effect=AssertionError('Unexpected filesystem access')):
                with self.assertRaises(oci.Invalid, msg=name): oci.new_output(self.root / name)

    def test_deep_json_and_non_regular_elf_input_are_rejected(self):
        (self.layout / 'index.json').write_bytes(b'[' * 2000 + b'0' + b']' * 2000)
        with self.assertRaises(oci.Invalid): oci.verify(self.layout)
        with self.assertRaises(oci.Invalid): oci.build(self.root, self.root / 'not-created')
        self.assertFalse((self.root / 'not-created').exists())


if __name__ == '__main__': unittest.main()
