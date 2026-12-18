/* HVA shared UI behaviour: navigation, flashes, confirms, demo helper. */
(function () {
  "use strict";

  /* ---- flash messages ---------------------------------------------- */
  document.addEventListener("click", function (event) {
    var close = event.target.closest("[data-flash-close]");
    if (close) {
      var flash = close.closest(".flash");
      if (flash) flash.remove();
      var stack = document.getElementById("flash-stack");
      if (stack && !stack.querySelector(".flash")) stack.remove();
    }
  });

  /* ---- workspace sidebar (mobile) ---------------------------------- */
  var shell = document.getElementById("app-shell");
  var sideToggle = document.querySelector("[data-side-toggle]");
  var sideClose = document.querySelector("[data-side-close]");
  if (sideToggle && shell) {
    sideToggle.addEventListener("click", function () {
      shell.classList.toggle("side-open");
    });
  }
  if (sideClose && shell) {
    sideClose.addEventListener("click", function () {
      shell.classList.remove("side-open");
    });
  }

  /* ---- public navigation (mobile) ---------------------------------- */
  var navToggle = document.querySelector("[data-nav-toggle]");
  var publicLinks = document.querySelector(".public-links");
  if (navToggle && publicLinks) {
    navToggle.addEventListener("click", function () {
      publicLinks.classList.toggle("open");
    });
  }

  /* ---- destructive form confirmation ------------------------------- */
  document.addEventListener("submit", function (event) {
    var form = event.target.closest("[data-confirm]");
    if (form && !window.confirm(form.getAttribute("data-confirm"))) {
      event.preventDefault();
    }
  });

  /* ---- demo credentials helper ------------------------------------- */
  function fillDemo() {
    var identity = document.querySelector('input[name="identity"]');
    var password = document.querySelector('input[name="password"]');
    if (identity) identity.value = "demo";
    if (password) password.value = "demo1234";
    if (identity) identity.focus();
  }
  var fillButton = document.querySelector("[data-fill-demo]");
  if (fillButton) fillButton.addEventListener("click", fillDemo);
  if (/[?&]demo=1\b/.test(window.location.search)) fillDemo();
})();
