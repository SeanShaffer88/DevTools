import test from 'node:test';
import assert from 'node:assert/strict';
import { assertZipPath } from './zip-path.mjs';

test('retains ordinary upstream source names with spaces', () => {
  for (const name of ['PAL/App/NSIS/Contrib/Language files/English.nlf', 'PAL/App/NSIS/Docs/Modern UI 2/License.txt', 'Other/Source/BaseApp.c']) assert.doesNotThrow(() => assertZipPath(name));
});
test('refuses Windows aliases and malformed ZIP paths', () => {
  for (const name of ['../source.c', 'x/../source.c', 'x/./source.c', '/source.c', 'x//source.c', 'x./source.c', 'x /source.c', 'x/source.c ', 'x/source.c.', 'C:/source.c', 'x\\source.c', 'x/CON', 'x/nuL.txt', 'x/COM1.c', 'x/LPT9', 'x/CONIN$', 'x/source\u0000.c', 'x/source.c\n', 'x/source.c\r', '', null]) assert.throws(() => assertZipPath(name), /Unsafe ZIP path/);
});
