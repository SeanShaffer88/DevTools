// ==UserScript==
// @name         Review sample
// @namespace    devtools.agent.fixtures
// @version      1.0.0
// @match        <all_urls>
// @grant        GM_getValue
// @connect      *
// @require      http://example.com/library.js
// ==/UserScript==
(() => {
  document.body.innerHTML = unsafeWindow.example;
})();
