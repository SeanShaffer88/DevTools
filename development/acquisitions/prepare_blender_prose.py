"""Original MIT adaptation of reviewed manual pages, not a general rights parser.

Blender's manual grant excludes code/scripts/icons/logos. Keep only reviewed
unindented prose, removing directives, their indented content, code-like lines
and inline markup. Raw and stored identities are recorded by the capture step.
"""
import re

CODE_LINE = re.compile(r'^(?:import |from .+ import |def |class |return |for .+:|while .+:|if .+:|try:|except |#include|const |let |var |using |namespace |public |private |[{}\[\]])')


def adapt(raw):
    if len(raw) > 1024 * 1024:
        raise ValueError('Reviewed manual page exceeds 1 MiB')
    text = raw.decode('utf-8')
    stats = {'rawLines': len(text.splitlines()), 'omittedIndentedLines': 0,
             'omittedDirectiveLines': 0, 'omittedCodeLines': 0}
    kept = []
    for line in text.splitlines():
        if line and line[0].isspace():
            stats['omittedIndentedLines'] += 1
            continue
        if line.startswith('..') or line.startswith(':'):
            stats['omittedDirectiveLines'] += 1
            continue
        if CODE_LINE.match(line):
            stats['omittedCodeLines'] += 1
            continue
        # All inline literal/link/role text is omitted rather than assuming a
        # license for source snippets embedded in prose.
        line = re.sub(r':(?:[A-Za-z_][\w]*:)+`[^`]*`', '[reference omitted]', line)
        line = re.sub(r'``[^`]*``', '[code omitted]', line)
        line = re.sub(r'`[^`]*`[_]*', '[reference omitted]', line)
        if '`' in line:
            stats['omittedCodeLines'] += 1
            continue
        kept.append(line.removesuffix('::') + (':' if line.endswith('::') else ''))
    result = '\n'.join(kept)
    result = re.sub(r'\n{3,}', '\n\n', result).strip() + '\n'
    return result.encode('utf-8'), stats
