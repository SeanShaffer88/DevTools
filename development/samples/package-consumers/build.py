"""Original saved-Python broker for actual network-isolated package consumers."""
import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile


def main():
    if '--startup-check' in sys.argv:
        print('PACKAGE_BROKER_STARTUP_OK', flush=True)
        return
    physical, alias = os.environ.get('DEVTOOLS_PHYSICAL_ROOT'), os.environ.get('DEVTOOLS_DRIVE_ALIAS')

    def mapped(value):
        if isinstance(value, str) and physical and alias:
            if value.casefold() == physical.casefold():
                return alias
            if value.casefold().startswith(physical.casefold() + os.sep):
                return alias + value[len(physical) + 1:]
        if isinstance(value, dict):
            return {key: mapped(item) for key, item in value.items()}
        return value

    config = mapped(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig')))
    root, tools = Path(config['root']), config['tools']
    output, source = root / 'outputs', root / 'sources/samples/package-consumers'
    logs = output / 'logs'
    logs.mkdir()
    commands = []

    def run(name, executable, arguments, cwd=output, expected=0):
        (output / 'broker-status.json').write_text(json.dumps({'stage': name}), encoding='utf-8')
        result = subprocess.run([str(executable), *map(str, arguments)], cwd=cwd,
                                capture_output=True, timeout=180, shell=False)
        (logs / (name + '.stdout.txt')).write_bytes(result.stdout)
        (logs / (name + '.stderr.txt')).write_bytes(result.stderr)
        if len(result.stdout) + len(result.stderr) > 2 * 1024 * 1024:
            raise ValueError('Command output budget exceeded')
        commands.append({'name': name, 'executable': str(executable), 'arguments': list(map(str, arguments)),
                         'exitCode': result.returncode, 'expectedExit': expected})
        text = (result.stdout + b'\n' + result.stderr).decode('utf-8', errors='replace')
        if result.returncode != expected:
            raise ValueError(f'{name} exit {result.returncode}, expected {expected}: ' + text[-12000:])
        return text

    if run('node-version', tools['node'], ['--version']).strip() != 'v26.13.1':
        raise ValueError('Unexpected saved Node version')
    if 'Python 3.15.2' not in run('python-version', tools['python'], ['--version']):
        raise ValueError('Unexpected saved Python version')
    graph_path = root / 'sources/package-graphs.json'
    graph = json.loads(graph_path.read_text(encoding='utf-8'))
    project = output / 'typescript-project'
    project.mkdir()
    vendor = project / 'vendor'
    vendor.mkdir()
    lock = {'name': 'devtools-offline-package-consumer', 'version': '1.0.0', 'lockfileVersion': 3,
            'requires': True, 'packages': {}}
    manifest = {'name': lock['name'], 'version': lock['version'], 'private': True, 'dependencies': {}}
    for package in graph['npm']:
        target = vendor / package['filename']
        shutil.copyfile(root / 'sources/packages' / package['filename'], target)
        with tarfile.open(target, 'r:gz') as archive:
            member = archive.getmember('package/package.json')
            if not member.isfile() or member.size > 1024 * 1024:
                raise ValueError('Invalid npm package metadata')
            metadata = json.load(archive.extractfile(member))
        if metadata['name'] != package['name'] or metadata['version'] != package['version']:
            raise ValueError('Package archive identity differs from graph')
        integrity = 'sha512-' + base64.b64encode(hashlib.sha512(target.read_bytes()).digest()).decode('ascii')
        if package.get('integrity') and integrity != package['integrity']:
            raise ValueError('Registry integrity differs from saved archive')
        resolved = 'file:vendor/' + target.name
        manifest['dependencies'][package['name']] = resolved
        entry = {'version': metadata['version'], 'resolved': resolved, 'integrity': integrity}
        for key in ('dependencies', 'optionalDependencies', 'os', 'cpu', 'bin', 'engines', 'license'):
            if key in metadata:
                entry[key] = metadata[key]
        lock['packages']['node_modules/' + package['name']] = entry
    # npm validates omitted optional packages in the lock too. Retain exact
    # registry identities/platform selectors without downloading those binaries.
    for package in graph.get('npmOptionalPlatforms', []):
        lock['packages']['node_modules/' + package['name']] = {
            'version': package['version'], 'resolved': package['url'],
            'integrity': package['integrity'], 'optional': True,
            'os': package['os'], 'cpu': package['cpu'],
        }
    lock['packages'][''] = {'name': manifest['name'], 'version': manifest['version'], 'dependencies': manifest['dependencies']}
    (project / 'package.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    (project / 'package-lock.json').write_text(json.dumps(lock, indent=2), encoding='utf-8')
    for name in ('consumer.ts', 'intentional-error.ts', 'schema-consumer.cjs'):
        shutil.copyfile(source / name, project / name)
    cache = root / 'cache/npm'
    cache.mkdir()
    if any(cache.iterdir()):
        raise ValueError('Offline package cache must start empty')
    npm = Path(tools['node']).parent / 'node_modules/npm/bin/npm-cli.js'
    node_flags = ['--preserve-symlinks', '--preserve-symlinks-main']
    npm_flags = ['--offline', '--ignore-scripts', '--no-audit', '--no-fund', '--cache', cache]
    for number, package in enumerate(graph['npm']):
        run('npm-seed-' + str(number), tools['node'], [*node_flags, npm, 'cache', 'add', vendor / package['filename'], *npm_flags], cwd=project)
    run('npm-ci', tools['node'], [*node_flags, npm, 'ci', '--omit=optional', '--no-bin-links', *npm_flags], cwd=project)
    installed_lock = json.loads((project / 'node_modules/.package-lock.json').read_text(encoding='utf-8'))
    expected_installed = {'node_modules/' + item['name']: item['version'] for item in graph['npm']}
    actual_installed = {name: item['version'] for name, item in installed_lock['packages'].items()}
    if actual_installed != expected_installed:
        raise ValueError('npm installed graph differs from reviewed target closure')
    # Invoke the installed upstream wrapper directly; no PATH mutation or shell shim.
    compiler = project / 'node_modules/typescript/bin/tsc'
    version = run('typescript-version', tools['node'], [*node_flags, compiler, '--version'], cwd=project)
    if '7.0.2' not in version:
        raise ValueError('Unexpected TypeScript compiler version')
    compile_flags = ['--strict', '--target', 'es2022', '--module', 'commonjs', '--ignoreConfig']
    run('typescript-positive', tools['node'], [*node_flags, compiler, *compile_flags, '--outDir', 'dist', 'consumer.ts'], cwd=project)
    negative = run('typescript-negative', tools['node'], [*node_flags, compiler, *compile_flags, '--noEmit', 'intentional-error.ts'], cwd=project, expected=1)
    if 'TS2322' not in negative:
        raise ValueError('Expected type incompatibility diagnostic absent')
    if 'TYPESCRIPT_CONSUMER_OK assertions=3' not in run('typescript-runtime', tools['node'], [*node_flags, project / 'dist/consumer.js'], cwd=project):
        raise ValueError('Compiled TypeScript runtime assertions absent')
    if 'SCHEMA_CONSUMER_OK assertions=6' not in run('schema-positive-negative', tools['node'], [*node_flags, project / 'schema-consumer.cjs'], cwd=project):
        raise ValueError('JSON Schema positive/negative assertions absent')
    python_project = output / 'python-project'
    python_project.mkdir()
    for name in ('application.py', 'test_application.py', 'test_intentional.py', 'pytest.ini'):
        shutil.copyfile(source / name, python_project / name)
    python_args = [source / 'pytest_bootstrap.py', root / 'sources/python-vendor', graph_path, python_project]
    positive = run('pytest-positive', tools['python'], [*python_args, 'test_application.py'], cwd=python_project)
    negative = run('pytest-negative', tools['python'], [*python_args, 'test_intentional.py'], cwd=python_project, expected=1)
    if '6 passed' not in positive or 'PYTHON_PACKAGE_GRAPH_OK' not in positive:
        raise ValueError('Pytest positive cases or dependency closure evidence absent')
    if '1 failed' not in negative or 'INTENTIONAL_PACKAGE_FAILURE' not in negative:
        raise ValueError('Intentional pytest assertion failure not observed')
    artifacts = []
    for file in (project / 'package-lock.json', project / 'dist/consumer.js'):
        text = str(file)
        if physical and alias and text.casefold().startswith(alias.casefold()):
            text = str(Path(physical) / text[len(alias):])
        artifacts.append({'path': text, 'sizeBytes': file.stat().st_size, 'sha256': hashlib.sha256(file.read_bytes()).hexdigest()})
    (output / 'verification.json').write_text(json.dumps({'valid': True, 'commands': commands, 'artifacts': artifacts,
        'npmPackages': len(graph['npm']), 'pythonPackages': len(graph['python']), 'typescriptAssertions': 3,
        'schemaAssertions': 6, 'pytestTests': 6, 'negativeTypeScriptExit': 1, 'negativePytestExit': 1,
        'executionRootAlias': alias, 'physicalRoot': physical,
        'limitations': ['Windows x64 pinned fixture package graphs only; no arbitrary project closure.',
                        'Embedded Python uses app-private extracted wheels, not pip management.',
                        'Ajv fixture assertions do not certify full JSON Schema conformance.']}, indent=2), encoding='utf-8')
    print('PACKAGE_CONSUMERS_PASS typescript=3 schema=6 pytest=6', flush=True)


if __name__ == '__main__':
    main()
