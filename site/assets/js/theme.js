// Sets <html data-theme> from the visitor's system setting before the page paints, so the kit tokens
// (assets/kit/tokens.css: light by default, dark under [data-theme="dark"]) follow light or dark mode.
// No storage, no cookie, no network: the site keeps nothing about the visitor. Loaded as a file (script-src 'self'),
// never inline, so the Content-Security-Policy needs no 'unsafe-inline' or nonce.
(function () {
  var root = document.documentElement;
  var query = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;

  function apply() {
    root.setAttribute("data-theme", query && query.matches ? "dark" : "light");
  }

  apply();
  if (query) {
    if (query.addEventListener) {
      query.addEventListener("change", apply);
    } else if (query.addListener) {
      query.addListener(apply);
    }
  }
})();
