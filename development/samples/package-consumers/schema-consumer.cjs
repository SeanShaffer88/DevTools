/* Original local JSON Schema 2020-12 validation fixture, no remote schema loading. */
const assert = require('node:assert/strict');
const Ajv2020 = require('ajv/dist/2020');
const ajv = new Ajv2020({ allErrors: true, strict: true });
ajv.addSchema({ $id: 'https://devtools.invalid/item', type: 'object', required: ['id', 'label'],
  properties: { id: { type: 'integer', minimum: 1 }, label: { type: 'string', minLength: 1 } },
  additionalProperties: false });
const validate = ajv.compile({ $schema: 'https://json-schema.org/draft/2020-12/schema',
  type: 'array', minItems: 1, items: { $ref: 'https://devtools.invalid/item' } });
assert.equal(validate([{ id: 1, label: 'Offline' }]), true);
assert.equal(validate([{ id: 0, label: '' }]), false);
assert(validate.errors.some(error => error.keyword === 'minimum'));
assert(validate.errors.some(error => error.keyword === 'minLength'));
assert.equal(validate([{ id: 1, label: 'Offline', unknown: true }]), false);
assert.equal(validate([]), false);
console.log('SCHEMA_CONSUMER_OK assertions=6');
