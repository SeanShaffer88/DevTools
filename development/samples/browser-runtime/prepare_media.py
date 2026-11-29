"""Original MIT: extract only pinned font/icon resources into a new owned fixture."""
import argparse, hashlib, json, pathlib, zipfile
p = argparse.ArgumentParser()
p.add_argument('--repository', type=pathlib.Path, required=True)
p.add_argument('--resource-root', type=pathlib.Path, required=True)
p.add_argument('--destination', type=pathlib.Path, required=True)
a = p.parse_args()
a.destination.mkdir(exist_ok=False)
inv = json.loads((a.repository/'development/acquisitions/inventory.json').read_text())
rows = []
choices = [('jetbrains-mono-fonts', 'fonts/webfonts/JetBrainsMono-Regular.woff2', 'font.woff2'), ('jetbrains-mono-fonts','OFL.txt','OFL.txt'), ('lucide-source','lucide-c1a02a04d4f3f7049d44567d62b8b06cff0b9103/icons/check.svg','check.svg'), ('lucide-source','lucide-c1a02a04d4f3f7049d44567d62b8b06cff0b9103/LICENSE','lucide-LICENSE')]
for identity, member, name in choices:
    record = next(x for x in inv['artifacts'] if x['id'] == identity)
    assert len(record['pieces']) == 1, 'Expected single pinned ZIP'
    archive = a.resource_root/'development/acquisitions'/record['pieces'][0]['path']
    assert archive.is_file() and not archive.is_symlink()
    assert archive.stat().st_size == record['sizeBytes']
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == record['sha256']
    with zipfile.ZipFile(archive) as z:
        info = z.getinfo(member)
        assert info.file_size < 1024*1024 and not info.is_dir()
        data = z.read(info)
    (a.destination/name).write_bytes(data)
    rows.append({'artifact': identity, 'archiveSha256': record['sha256'], 'member': member, 'output': name, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)})
(a.destination/'identities.json').write_text(json.dumps(rows, indent=2)+'\n')
