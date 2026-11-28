'use strict';
// This explicit browser entrypoint is separate from the reusable module.
globalThis.OfflineReference.init(globalThis);
globalThis.document.documentElement.dataset.referenceReady = 'true';
