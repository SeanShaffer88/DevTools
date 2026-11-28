// Original MIT fixture ZIP-path contract; Windows extraction aliases are refused.
export function assertZipPath(name) {
  if (typeof name !== 'string' || name.length > 1024 || /[^a-zA-Z0-9_. /-]/.test(name) || name.startsWith('/')) throw Error('Unsafe ZIP path');
  for (const part of name.split('/')) {
    if (!part || part === '.' || part === '..' || /[ .]$/.test(part) || /^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)/i.test(part)) throw Error('Unsafe ZIP path');
  }
}
