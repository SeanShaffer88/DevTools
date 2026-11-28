# Node.js and selected npm package graphs

Status: **partial**. This is selected payload coverage, not a complete arbitrary-project toolchain.

Acquired payload IDs: `node-win-x64`, `npm-typescript`, `npm-typescript-win32-x64`, `npm-ajv`, `npm-fast-uri`, `npm-fast-deep-equal`, `npm-json-schema-traverse`, `npm-require-from-string`, `typescript-go-source`.

Saved Node/npm plus complete selected Windows x64 TypeScript7.0.2 and Ajv8.20.0 runtime graphs, exact TypeScript compiler source and component notices are retained. Other targets, upstream development/bootstrap graphs and arbitrary project package-lock/cache/install scripts remain project-specific; see PACKAGE-GRAPHS.md.

Read [the exact graph and rights notes](../PACKAGE-GRAPHS.md) and [consumer instructions](../../samples/package-consumers/README.md). Archive inspection and actual network-denied consumption are distinct checks.

Verify local identity and inert archive contents: `python development/acquisitions/verify.py verify`.
