(function (host, factory) {
  'use strict';
  if (typeof module === 'object' && module.exports) module.exports = factory(require('./messages.js'));
  else host.OfflineReference = factory(host.OfflineMessages);
})(typeof globalThis === 'object' ? globalThis : this, function (messages) {
  'use strict';
  const own = (object, key) => object !== null && typeof object === 'object' && Object.hasOwn(object, key);
  function lookup(locale, key) {
    let value = own(messages, locale) ? messages[locale] : undefined;
    for (const part of key.split('.')) value = own(value, part) ? value[part] : undefined;
    return typeof value === 'string' ? value : undefined;
  }
  function format(text, values = {}) {
    const stripped = text.replace(/\{([A-Za-z][A-Za-z0-9_]*)\}/g, '');
    if (/[{}]/.test(stripped)) throw new TypeError('Unsupported formatting: simple {name} only');
    return text.replace(/\{([A-Za-z][A-Za-z0-9_]*)\}/g, (whole, key) => {
      if (!own(values, key)) return whole;
      if (!['string', 'number', 'boolean'].includes(typeof values[key])) throw new TypeError('Format values must be primitives');
      return String(values[key]);
    });
  }
  function translate(locale, key, values = {}) {
    return format(lookup(locale, key) ?? lookup('en', key) ?? key, values);
  }
  function tabIndex(index, key, count) {
    if (!Number.isInteger(count) || count < 1 || !Number.isInteger(index) || index < 0 || index >= count) throw new RangeError('Invalid tab state');
    if (key === 'Home') return 0;
    if (key === 'End') return count - 1;
    if (key === 'ArrowRight') return (index + 1) % count;
    if (key === 'ArrowLeft') return (index + count - 1) % count;
    return null;
  }
  function init(host) {
    const doc = host.document;
    if (!doc || typeof doc.querySelectorAll !== 'function') throw new TypeError('A document host is required');
    const language = doc.getElementById('language');
    const name = doc.getElementById('name');
    const status = doc.getElementById('status');
    const opener = doc.getElementById('open-note');
    const closer = doc.getElementById('close-note');
    const dialog = doc.getElementById('project-note');
    const tabs = Array.from(doc.querySelectorAll('[role="tab"]'));
    if (!language || !name || !status || !opener || !closer || !dialog || tabs.length !== 2) throw new TypeError('Required reference elements are missing');
    let lastFocus = null;
    const listeners = [];
    function listen(target, type, action) {
      target.addEventListener(type, action);
      listeners.push(() => target.removeEventListener(type, action));
    }
    function render() {
      const locale = own(messages, language.value) ? language.value : 'en';
      doc.documentElement.lang = locale;
      doc.title = translate(locale, 'app.title');
      for (const node of doc.querySelectorAll('[data-i18n]')) node.textContent = translate(locale, node.dataset.i18n);
      for (const node of doc.querySelectorAll('[data-i18n-aria-label]')) node.setAttribute('aria-label', translate(locale, node.dataset.i18nAriaLabel));
      status.textContent = translate(locale, 'app.greeting', {name: name.value.trim() || translate(locale, 'app.defaultName')});
    }
    function select(index, focus) {
      tabs.forEach((tab, current) => {
        const active = index === current;
        tab.setAttribute('aria-selected', String(active));
        tab.tabIndex = active ? 0 : -1;
        const panel = doc.getElementById(tab.getAttribute('aria-controls'));
        if (!panel) throw new TypeError('Tab panel is missing');
        panel.hidden = !active;
      });
      if (focus) tabs[index].focus();
    }
    tabs.forEach((tab, index) => {
      listen(tab, 'click', () => select(index, true));
      listen(tab, 'keydown', event => {
        const target = tabIndex(index, event.key, tabs.length);
        if (target === null) return;
        event.preventDefault();
        select(target, true);
      });
    });
    listen(language, 'change', render);
    listen(name, 'input', render);
    listen(opener, 'click', () => {
      if (typeof dialog.showModal !== 'function') {
        status.textContent = translate(language.value, 'dialog.unsupported');
        return;
      }
      lastFocus = doc.activeElement;
      dialog.showModal();
      closer.focus();
    });
    listen(dialog, 'close', () => {
      if (lastFocus && lastFocus.isConnected && typeof lastFocus.focus === 'function') lastFocus.focus();
    });
    select(0, false);
    render();
    return Object.freeze({render, dispose() { for (const remove of listeners) remove(); }});
  }
  return Object.freeze({translate, format, tabIndex, init});
});
