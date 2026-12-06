/* Loads data.csv, the single source of the database, for the table, the map
 * and the home page. Requires PapaParse (resources/papaparse-5.4.1.min.js).
 *
 *   WEC.load().then(function (db) {
 *     db.fields  // column names, in file order
 *     db.rows    // array of {column: value} objects
 *   });
 */
window.WEC = (function () {
  var DATA_URL = 'data.csv';

  function load() {
    // 'no-cache' revalidates with the server on every visit, so edits to
    // data.csv show at once, while unchanged data is not downloaded again.
    return fetch(DATA_URL, { cache: 'no-cache' })
      .then(function (r) {
        if (!r.ok) throw new Error('Could not load ' + DATA_URL + ' (HTTP ' + r.status + ')');
        return r.text();
      })
      .then(function (text) {
        var parsed = Papa.parse(text.replace(/^﻿/, '').trim(), {
          header: true,
          delimiter: ';',
          skipEmptyLines: true,
          transformHeader: function (h) { return h.trim(); },
          transform: function (v) { return (v || '').trim(); }
        });
        if (parsed.errors.length) console.warn('data.csv parse warnings:', parsed.errors);
        return { fields: parsed.meta.fields, rows: parsed.data };
      });
  }

  function splitList(value) {
    return (value || '').split(';').map(function (s) { return s.trim(); }).filter(Boolean);
  }

  function escapeHtml(value) {
    return String(value == null ? '' : value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  /* Number used to sort a cell: years, '1990s', ranges like '60-90' (lower
   * bound), plain numbers. 'Unknown' and blanks sort first; '-' ("not
   * applicable", e.g. still in operation) sorts last. */
  function sortKey(value) {
    if (value === '-') return 1e9;
    var m = /^(\d+(?:\.\d+)?)/.exec(value || '');
    return m ? parseFloat(m[1]) : -1;
  }

  function isUrl(value) {
    return /^https?:\/\/\S+$/i.test(value);
  }

  /* "Photo: <credit>" line for a project's photo, linked to the original when
   * known. Empty while the credit is still 'Unknown'. */
  function creditHtml(row) {
    var credit = row['Figure credit'];
    if (!credit || credit === 'Unknown') return '';
    var text = escapeHtml(credit);
    var src = row['Figure source'];
    if (src && isUrl(src)) {
      text = '<a href="' + escapeHtml(src) + '" target="_blank" rel="noopener">' + text + '</a>';
    }
    return '<span class="photo-credit">Photo: ' + text + '</span>';
  }

  return {
    load: load,
    creditHtml: creditHtml,
    splitList: splitList,
    escapeHtml: escapeHtml,
    sortKey: sortKey,
    isUrl: isUrl
  };
})();
