const test = require('node:test');
const assert = require('node:assert/strict');
const api = require('./app.js');
const fs = require('node:fs');
const path = require('node:path');

test('translation uses nested own keys, locale fallback and safe simple formatting', () => {
  assert.equal(api.translate('de', 'app.greeting', {name: '<script>'}), 'Hallo, <script>!');
  assert.equal(api.translate('unknown', 'app.title'), 'Offline Reference Lab');
  assert.equal(api.translate('en', 'missing.key'), 'missing.key');
  assert.equal(api.translate('en', '__proto__.toString'), '__proto__.toString');
  assert.throws(() => api.format('{count, plural, other{Items}}', {}), /Unsupported/);
  assert.equal(api.format('Hello {name}', {}), 'Hello {name}');
});

test('tab navigation handles wrap, Home, End and unsupported keys', () => {
  assert.equal(api.tabIndex(0, 'ArrowLeft', 2), 1);
  assert.equal(api.tabIndex(1, 'ArrowRight', 2), 0);
  assert.equal(api.tabIndex(1, 'Home', 2), 0);
  assert.equal(api.tabIndex(0, 'End', 2), 1);
  assert.equal(api.tabIndex(0, 'Escape', 2), null);
});

test('initialization is explicit and rejects missing host contracts', () => {
  assert.throws(() => api.init({}), /document/);
});

test('embedded classic-script dictionaries equal reviewed JSON', () => {
  const messages = require('./messages.js');
  for (const locale of ['en', 'de', 'es', 'fr']) {
    assert.deepEqual(messages[locale], JSON.parse(fs.readFileSync(path.join(__dirname, 'locales', locale + '.json'), 'utf8')));
  }
});

test('bounded host fixture verifies safe text, tab events, focus restoration and disposal', () => {
  const elements = new Map();
  const document = {documentElement: {}, activeElement: null};
  class Element {
    constructor(id) {
      this.id = id; this.value = ''; this.dataset = {}; this.attrs = {}; this.handlers = new Map(); this.isConnected = true;
      elements.set(id, this);
    }
    addEventListener(type, fn) { this.handlers.set(type, fn); }
    removeEventListener(type, fn) { if (this.handlers.get(type) === fn) this.handlers.delete(type); }
    emit(type, event = {}) { this.handlers.get(type)?.(event); }
    setAttribute(name, value) { this.attrs[name] = value; }
    getAttribute(name) { return this.attrs[name]; }
    focus() { document.activeElement = this; }
    set innerHTML(_value) { throw Error('HTML interpolation is forbidden'); }
  }
  for (const id of ['language', 'name', 'status', 'open-note', 'close-note', 'project-note', 'overview', 'checklist', 'tab-overview', 'tab-checklist', 'title', 'tablist']) new Element(id);
  elements.get('language').value = 'en';
  elements.get('name').value = '<img src=x onerror=alert(1)>';
  elements.get('title').dataset.i18n = 'app.title';
  elements.get('tablist').dataset.i18nAriaLabel = 'tabs.label';
  const tabs = [elements.get('tab-overview'), elements.get('tab-checklist')];
  tabs[0].attrs['aria-controls'] = 'overview'; tabs[1].attrs['aria-controls'] = 'checklist';
  document.getElementById = id => elements.get(id);
  document.querySelectorAll = selector => selector === '[role="tab"]' ? tabs : selector === '[data-i18n]' ? [elements.get('title')] : selector === '[data-i18n-aria-label]' ? [elements.get('tablist')] : [];
  const dialog = elements.get('project-note');
  dialog.showModal = () => { dialog.open = true; };
  const controller = api.init({document});
  assert.equal(elements.get('status').textContent, 'Hello, <img src=x onerror=alert(1)>!');
  let prevented = false;
  tabs[0].emit('keydown', {key: 'ArrowRight', preventDefault() { prevented = true; }});
  assert.equal(prevented, true);
  assert.equal(document.activeElement, tabs[1]);
  assert.equal(elements.get('overview').hidden, true);
  assert.equal(elements.get('checklist').hidden, false);
  elements.get('open-note').focus();
  elements.get('open-note').emit('click');
  assert.equal(dialog.open, true);
  assert.equal(document.activeElement, elements.get('close-note'));
  dialog.emit('close');
  assert.equal(document.activeElement, elements.get('open-note'));
  elements.get('language').value = 'de'; elements.get('language').emit('change');
  assert.equal(document.documentElement.lang, 'de');
  assert.equal(elements.get('tablist').attrs['aria-label'], 'Referenzbereiche');
  controller.dispose();
  assert.equal([...elements.values()].reduce((count, element) => count + element.handlers.size, 0), 0);
});
