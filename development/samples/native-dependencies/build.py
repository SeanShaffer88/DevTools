"""Original MIT isolated build broker; standard library and saved tools only."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

if '--startup-check' in sys.argv:
    print('KIT_BROKER_STARTUP_OK', flush=True)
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


def persistent_path(value):
    text = str(value)
    if physical and alias and text.casefold().startswith(alias.casefold()):
        return str(Path(physical) / text[len(alias):])
    return text


config = mapped(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig')))
root = Path(config['root'])
output = root / 'outputs'
log = output / 'logs'
log.mkdir()
commands = []


def run(name, executable, arguments, expected=0):
    (output / 'broker-status.json').write_text(json.dumps({'stage': name}), encoding='utf-8')
    result = subprocess.run([str(executable), *map(str, arguments)], cwd=output,
                            capture_output=True, timeout=240, shell=False)
    (log / (name + '.stdout.txt')).write_bytes(result.stdout)
    (log / (name + '.stderr.txt')).write_bytes(result.stderr)
    if len(result.stdout) + len(result.stderr) > 2 * 1024 * 1024: raise ValueError('Command output budget exceeded')
    commands.append({'name': name, 'executable': str(executable), 'arguments': list(map(str, arguments)),
                     'exitCode': result.returncode, 'expectedExit': expected})
    text = (result.stdout + b'\n' + result.stderr).decode('utf-8', errors='replace')
    if result.returncode != expected: raise ValueError(name + ' failed: ' + text[-12000:])
    return text


samples = root / 'sources/samples'
source = samples / 'native-dependencies'
native, lua = output / 'native.zip', output / 'lua.zip'
exporter = root / 'sources/resource_bundle.py'
repository = root / 'sources/repository'
tools = config['tools']
if run('zig-version', tools['zig'], ['version']).strip() != '0.17.1': raise ValueError('Expected pinned Zig 0.17.1')
if 'Lua 5.1.5' not in run('lua-version', tools['lua'], ['-v']): raise ValueError('Expected matching Lua 5.1.5')
if 'Python 3.15.2' not in run('python-version', tools['python'], ['--version']): raise ValueError('Expected pinned saved Python 3.15.2')
run('native-bundle', tools['python'], [exporter, '--root', repository, '--sources', 'doctest', 'cjson', 'uthash', 'qoi', 'nlohmann-json', '--output', native])
run('lua-bundle', tools['python'], [exporter, '--root', repository, '--sources', 'luaunit', 'libserialize', 'libdeflate', '--output', lua])
consumer, lua_consumer = output / 'independent-native', output / 'independent-lua'
run('native-extract', tools['python'], [source / 'unpack.py', native, consumer])
run('lua-extract', tools['python'], [source / 'unpack.py', lua, lua_consumer])
shutil.copyfile(source / 'consumer.cpp', consumer / 'consumer.cpp')
shutil.copyfile(samples / 'lua-dependencies/consumer.lua', lua_consumer / 'consumer.lua')
shutil.copyfile(samples / 'LICENSE', consumer / 'LICENSE')
shutil.copyfile(samples / 'LICENSE', lua_consumer / 'LICENSE')
vendor = consumer / 'development/vendor'
obj = consumer / 'cjson.o'
run('cjson-compile', tools['zig'], ['cc', '-O1', '-c', vendor / 'cjson/cJSON.c', '-o', obj])
executable = consumer / 'dependency-consumer.exe'
includes = [item for relative in ('doctest', 'cjson', 'uthash/src', 'qoi', 'nlohmann-json/single_include') for item in ('-I', vendor / relative)]
run('cpp-compile', tools['zig'], ['c++', '-std=c++17', '-O1', consumer / 'consumer.cpp', obj, *includes, '-o', executable])
positive = run('native-positive', executable, [])
negative = run('native-negative', executable, ['--intentional-failure'], 1)
counts = re.search(r'assertions:\s+(\d+)', positive)
if not counts or int(counts[1]) < 15 or '0 failed' not in positive: raise ValueError('Native positive assertions missing')
if 'Intentional failure' not in negative or '1 failed' not in negative: raise ValueError('Native assertion failure not observed')
lua_positive = run('lua-positive', tools['lua'], [lua_consumer / 'consumer.lua', lua_consumer])
lua_negative = run('lua-negative', tools['lua'], [lua_consumer / 'consumer.lua', lua_consumer, '--intentional-failure'], 1)
if 'LUA_KIT_RESULT tests=4 failures=0' not in lua_positive or 'LUA_KIT_RESULT tests=4 failures=1' not in lua_negative:
    raise ValueError('Lua positive/negative counts missing')
artifacts = [{'path': persistent_path(file), 'sizeBytes': file.stat().st_size, 'sha256': hashlib.sha256(file.read_bytes()).hexdigest()}
             for file in (native, lua, executable)]
(output / 'verification.json').write_text(json.dumps({'valid': True, 'commands': commands, 'artifacts': artifacts,
    'executionRootAlias': alias, 'physicalRoot': physical,
    'nativeAssertions': int(counts[1]), 'luaTests': 4, 'negativeNativeExit': 1, 'negativeLuaExit': 1,
    'limitations': ['No real WoW client testing.', 'Third-party libraries tested only with these bounded original fixtures.',
                    'CMake configuration supplied; this run used saved Zig directly.']}, indent=2), encoding='utf-8')
print('DEPENDENCY_KITS_PASS nativeAssertions=' + counts[1] + ' luaTests=4')
