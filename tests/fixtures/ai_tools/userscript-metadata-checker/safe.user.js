// ==UserScript==
// @name         Safe sample
// @namespace    devtools.agent.fixtures
// @version      1.0.0
// @match        https://example.com/reports/*
// @grant        none
// ==/UserScript==
(() => {
  "use strict";
  const status = document.createElement("p");
  status.textContent = "Ready";
  document.body.appendChild(status);
})();
