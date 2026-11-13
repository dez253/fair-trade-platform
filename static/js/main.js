/**
 * FairTradeUG — shared frontend behaviour.
 * Phase 1: loading indicator and global helpers.
 * Later phases add marketplace search, charts and dynamic forms here.
 */
(function () {
  "use strict";

  // Show the loading overlay while a form with data-loading is submitted,
  // so users get feedback on slow connections.
  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (form.hasAttribute("data-loading")) {
      var overlay = document.getElementById("ft-loading");
      if (overlay) {
        overlay.classList.add("is-active");
      }
    }
  });

  // Auto-dismiss Bootstrap alerts after 6 seconds.
  document.addEventListener("DOMContentLoaded", function () {
    window.setTimeout(function () {
      document.querySelectorAll(".alert-dismissible").forEach(function (el) {
        var alert = bootstrap.Alert.getOrCreateInstance(el);
        alert.close();
      });
    }, 6000);
  });
})();
