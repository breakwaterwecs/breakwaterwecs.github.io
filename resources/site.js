/* Shared navbar and footer for every page.
 *
 * Load with <script src="resources/site.js"></script> as the first element of
 * <body>. The markup is built synchronously (no fetch), so it shows without a
 * flash, also works when a page is opened straight from disk, and marks the
 * current page in the menu.
 *
 * It also exposes the bar heights as CSS variables --nav-h and --footer-h so
 * pages can keep content clear of them (e.g. the map's attribution).
 */
(function () {
  var PAGES = [
    ['index.html', 'Home'],
    ['map.html', 'Map'],
    ['database.html', 'Database'],
    ['about.html', 'About']
  ];

  var current = location.pathname.split('/').pop() || 'index.html';
  // The map fills the screen, so its footer stays fixed at the bottom.
  if (current === 'map.html') document.body.classList.add('footer-fixed');

  var links = PAGES.map(function (p) {
    var active = p[0] === current;
    return '<li><a href="' + p[0] + '"' + (active ? ' class="active" aria-current="page"' : '') + '>' + p[1] + '</a></li>';
  }).join('');

  document.body.insertAdjacentHTML('afterbegin',
    '<nav class="site-nav" aria-label="Main"><ul>' + links + '</ul></nav>');

  function addFooter() {
    document.body.insertAdjacentHTML('beforeend',
      '<footer class="site-footer"><p>The text and data on this website are licensed under the ' +
      '<a href="https://creativecommons.org/licenses/by-sa/4.0/" rel="license">Creative Commons ' +
      'Attribution-ShareAlike 4.0 International License (CC BY-SA 4.0)</a>. ' +
      'Photos belong to their respective owners and are not covered by this licence.</p></footer>');
    updateHeights();
  }

  function updateHeights() {
    var nav = document.querySelector('.site-nav');
    var footer = document.querySelector('.site-footer');
    var root = document.documentElement.style;
    if (nav) root.setProperty('--nav-h', nav.offsetHeight + 'px');
    if (footer) root.setProperty('--footer-h', document.body.classList.contains('footer-fixed') ? footer.offsetHeight + 'px' : '0px');
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', addFooter);
  } else {
    addFooter();
  }
  updateHeights();
  window.addEventListener('resize', updateHeights);
  // Web fonts change the bar heights once they arrive.
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(updateHeights);
})();
