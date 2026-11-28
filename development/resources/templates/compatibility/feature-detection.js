// Original example; call explicitly. No import-time side effects.
export function detectCapabilities(host = globalThis) {
  let storage = false;
  try { storage = typeof host.localStorage !== 'undefined'; } catch { /* Access denied. */ }
  return Object.freeze({
    storage,
    reducedMotionQuery: typeof host.matchMedia === 'function',
    clipboard: typeof host.navigator?.clipboard?.writeText === 'function',
  });
}
// Availability does not establish permission; catch errors when using each API.
