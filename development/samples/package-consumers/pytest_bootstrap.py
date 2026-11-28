"""App-private embedded Python dependency path; no pip/site installation."""
import importlib.metadata
import json
from pathlib import Path
import sys


def main():
    vendor, graph_path, project, test_file = map(Path, sys.argv[1:5])
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(vendor))
    sys.path.insert(0, str(project))
    from packaging.requirements import Requirement
    from packaging.utils import canonicalize_name
    from packaging.markers import default_environment
    graph = json.loads(graph_path.read_text(encoding='utf-8'))
    expected = {canonicalize_name(item['name']): item['version'] for item in graph['python']}
    installed = {canonicalize_name(dist.metadata['Name']): dist
                 for dist in importlib.metadata.distributions(path=[str(vendor)])}
    if set(installed) != set(expected):
        raise ValueError('App-private wheel graph differs from reviewed package set')
    environment = {**default_environment(), 'extra': ''}
    checked = []
    for name, dist in installed.items():
        if dist.version != expected[name]:
            raise ValueError('App-private wheel version mismatch')
        for text in dist.requires or []:
            requirement = Requirement(text)
            if requirement.marker and not requirement.marker.evaluate(environment):
                continue
            target = canonicalize_name(requirement.name)
            if target not in installed or installed[target].version not in requirement.specifier:
                raise ValueError('Missing or incompatible transitive dependency: ' + text)
            checked.append({'package': name, 'requirement': text})
    print('PYTHON_PACKAGE_GRAPH_OK ' + json.dumps({'packages': len(installed), 'activeRequirements': checked}), flush=True)
    import pytest
    return pytest.main([str(project / test_file), '-q', '-p', 'no:cacheprovider', '--color=no', '--tb=short', '-c', str(project / 'pytest.ini')])


if __name__ == '__main__':
    raise SystemExit(main())
