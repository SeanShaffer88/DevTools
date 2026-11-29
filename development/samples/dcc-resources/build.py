"""Original MIT broker: saved tool builds, real packed consumers, no engine mocks."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

if '--startup-check' in sys.argv:
    print('DCC_BROKER_STARTUP_OK', flush=True)
    raise SystemExit(0)

physical = os.environ.get('DEVTOOLS_PHYSICAL_ROOT')
alias = os.environ.get('DEVTOOLS_DRIVE_ALIAS')


def mapped(value):
    if isinstance(value, str) and physical and alias:
        if value.casefold() == physical.casefold(): return alias
        if value.casefold().startswith(physical.casefold() + os.sep): return alias + value[len(physical) + 1:]
    if isinstance(value, list): return [mapped(v) for v in value]
    if isinstance(value, dict): return {k: mapped(v) for k, v in value.items()}
    return value


def persisted(path):
    text = str(path)
    return str(Path(physical) / text[len(alias):]) if alias and physical and text.casefold().startswith(alias.casefold()) else text


config = mapped(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig')))
root = Path(config['root'])
tools = config['tools']
output = root / 'outputs'
logs = output / 'logs'
logs.mkdir()
commands = []


def run(name, executable, arguments):
    (output / 'broker-status.json').write_text(json.dumps({'stage': name}))
    # File handles avoid pipe-capture deadlocks under AppContainer.
    stdout, stderr = logs / (name + '.stdout.txt'), logs / (name + '.stderr.txt')
    with stdout.open('wb') as out, stderr.open('wb') as err:
        process = subprocess.run([str(executable), *map(str, arguments)], cwd=output,
                                 stdout=out, stderr=err, timeout=240, shell=False)
    record = {'name': name, 'executable': persisted(executable), 'arguments': [persisted(a) for a in arguments],
              'exitCode': process.returncode, 'stdout': persisted(stdout), 'stderr': persisted(stderr)}
    commands.append(record)
    (output / 'commands.json').write_text(json.dumps(commands, indent=2))
    if stdout.stat().st_size + stderr.stat().st_size > 2 * 1024 * 1024: raise ValueError('Output budget exceeded')
    text = (stdout.read_bytes() + b'\n' + stderr.read_bytes()).decode('utf-8', errors='replace')
    if process.returncode != 0: raise ValueError(name + ' failed: ' + text[-12000:])
    return text


def identity(path):
    return {'sizeBytes': path.stat().st_size, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def pack(path, files):
    records = [{'path': name, **identity(file)} for name, file in sorted(files.items())]
    manifest = {'schemaVersion': 1, 'sources': [{'id': 'devtools-original-dcc-1.0.0', 'files': records}]}
    data = {name: file.read_bytes() for name, file in files.items()}
    data['bundle.json'] = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode()
    with zipfile.ZipFile(path, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        for name, content in sorted(data.items()):
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, content)


repository = root / 'sources/repository'
original = repository / 'development/dcc-resources/original'
sdk = repository / 'development/dcc-resources/third-party/unity-native-audio'
samples = root / 'sources/samples'
source = samples / 'dcc-resources'
if run('zig-version', tools['zig'], ['version']).strip() != '0.17.1': raise ValueError('Unexpected Zig version')
if 'Python 3.15.2' not in run('python-version', tools['python'], ['--version']): raise ValueError('Unexpected saved Python')
native = output / 'AudioPluginDevToolsGain.dll'
include = sdk / 'NativeCode'
common = ['-std=c++17', '-O2', '-target', 'x86_64-windows-gnu', '-I', include]
run('gain-build', tools['zig'], ['c++', *common, '-shared', original / 'unity/native-gain/gain.cpp', '-o', native])
native_pack = output / 'unity-native-gain.zip'
pack(native_pack, {'AudioPluginDevToolsGain.dll': native, 'src/gain.cpp': original / 'unity/native-gain/gain.cpp',
                   'LICENSE': original / 'LICENSE', 'README.md': original / 'README.md',
                   'sdk/AudioPluginInterface.h': include / 'AudioPluginInterface.h', 'sdk/LICENSE': sdk / 'LICENSE',
                   'sdk/source.json': root / 'requests/audio-sdk-source.json'})
consumer = output / 'independent-native'
run('native-unpack', tools['python'], [samples / 'native-dependencies/unpack.py', native_pack, consumer])
exe = consumer / 'consumer.exe'
run('consumer-build', tools['zig'], ['c++', *common[:-2], '-I', consumer / 'sdk', source / 'consumer.cpp', '-o', exe])
text = run('packed-native-consumer', exe, [consumer / 'AudioPluginDevToolsGain.dll'])
counts = re.search(r'DCC_NATIVE_RESULT assertions=(\d+) failures=(\d+)', text)
if not counts or int(counts[1]) < 400 or int(counts[2]) != 0: raise ValueError('Required ABI assertions absent')
instrumented = output / 'AudioPluginDevToolsGain-instrumented.dll'
run('instrumented-gain-build', tools['zig'], ['c++', *common, '-DDEVTOOLS_AUDIO_TELEMETRY=1', '-shared', original / 'unity/native-gain/gain.cpp', '-o', instrumented])
instrumented_pack = output / 'unity-native-gain-instrumented.zip'
pack(instrumented_pack, {'AudioPluginDevToolsGain.dll': instrumented,
    'src/gain.cpp': original / 'unity/native-gain/gain.cpp',
    'src/telemetry.h': original / 'unity/native-gain/telemetry.h',
    'src/telemetry_api.h': original / 'unity/native-gain/telemetry_api.h',
    'LICENSE': original / 'LICENSE', 'README.md': original / 'README.md',
    'sdk/AudioPluginInterface.h': include / 'AudioPluginInterface.h', 'sdk/LICENSE': sdk / 'LICENSE',
    'sdk/source.json': root / 'requests/audio-sdk-source.json'})
instrumented_consumer = output / 'independent-instrumented'
run('instrumented-unpack', tools['python'], [samples / 'native-dependencies/unpack.py', instrumented_pack, instrumented_consumer])
text = run('instrumented-packed-native-consumer', exe, [instrumented_consumer / 'AudioPluginDevToolsGain.dll'])
if not re.search(r'DCC_NATIVE_RESULT assertions=451 failures=0', text): raise ValueError('Instrumented numerical ABI regression')
telemetry_exe = instrumented_consumer / 'telemetry-consumer.exe'
run('telemetry-consumer-build', tools['zig'], ['c++', *common, '-I', original / 'unity/native-gain', source / 'telemetry_consumer.cpp', '-o', telemetry_exe])
text = run('telemetry-contract-consumer', telemetry_exe, [instrumented_consumer / 'AudioPluginDevToolsGain.dll'])
telemetry_counts = re.search(r'DCC_TELEMETRY_RESULT assertions=(\d+) failures=(\d+)', text)
if not telemetry_counts or int(telemetry_counts[1]) < 300 or int(telemetry_counts[2]): raise ValueError('Telemetry contracts failed')
text = run('normal-no-telemetry-exports', telemetry_exe, [consumer / 'AudioPluginDevToolsGain.dll', '--normal'])
if not re.search(r'DCC_NORMAL_TELEMETRY_ABSENT assertions=4 failures=0', text): raise ValueError('Normal build gained telemetry exports')
blender_pack = output / 'blender-addon.zip'
pack(blender_pack, {'__init__.py': original / 'blender/devtools_grid/__init__.py',
                    'blender_manifest.toml': original / 'blender/devtools_grid/blender_manifest.toml',
                    'asset_mesh.py': original / 'blender/asset_mesh.py',
                    'scene_template.py': original / 'blender/scene_template.py',
                    'LICENSE': original / 'LICENSE', 'README.md': original / 'README.md'})
blender = output / 'independent-blender'
run('blender-unpack', tools['python'], [samples / 'native-dependencies/unpack.py', blender_pack, blender])
syntax = [*blender.rglob('*.py')]
run('blender-python-syntax', tools['python'], ['-m', 'py_compile', *syntax])
# Separate consumer imports only the packed engine-neutral module, never bpy.
run('packed-mesh-consumer', tools['python'], [source / 'mesh_consumer.py', blender / 'asset_mesh.py'])
# Source unit tests have no writes/imported engine adapters.
unit_text = run('mesh-unit-tests', tools['python'], ['-B', repository / 'development/tests/test_dcc_resources.py', '-v'])
if not re.search(r'Ran 3 tests\b', unit_text) or not re.search(r'\bOK\s*$', unit_text):
    raise ValueError('Expected mesh tests were not observed')
artifacts = [{'path': persisted(p), **identity(p)} for p in (native_pack, instrumented_pack, blender_pack, native, instrumented, exe, telemetry_exe)]
(output / 'verification.json').write_text(json.dumps({'schemaVersion': 1, 'valid': True,
    'nativeAssertions': int(counts[1]), 'telemetryAssertions': int(telemetry_counts[1]), 'meshUnitTests': 3, 'commands': commands, 'artifacts': artifacts,
    'sdkHeader': identity(include / 'AudioPluginInterface.h'),
    'limitations': ['No Blender executable: bpy, add-on registration, scene/import/render/export unverified.',
                    'No Unity Editor: C#/shader compilation, Mixer integration, audio device and GPU unverified.',
                    'Windows x64 native ABI fixtures only; no realtime latency or other platforms qualified.']}, indent=2))
print('DCC_RESOURCES_PASS nativeAssertions=' + counts[1], flush=True)
