/* Fills the map with the projects in data.csv and adds the map filters.
 * Load after resources/qgis2web.js (it uses `map`, `createPopupField`,
 * `updatePopup`, `popupContent` and `popupCoord` defined there).
 *
 * Deep link: map.html?site=<Name> zooms to that project and opens its popup.
 */
(function () {
    var layer = lyr_WECintegratedBreakwaters_2;
    var source = jsonSource_WECintegratedBreakwaters_2;

    // Columns not shown in the popup.
    var SKIP = { 'Latitude': 1, 'Longitude': 1, 'Figure source': 1 };
    var FILTERS = ['Technology', 'Phase'];
    var esc = WEC.escapeHtml;

    function displayValue(field, value) {
        if (field === 'Figure') return value; // image file name, shown as a picture
        return WEC.splitList(value).map(esc).join('<br />');
    }

    function buildFeatures(db) {
        var fields = db.fields.filter(function (f) { return f.indexOf('Ref_') !== 0 && !SKIP[f]; });
        // Name first, then the remaining columns in file order.
        fields = ['Name'].concat(fields.filter(function (f) { return f !== 'Name'; }));

        var aliases = {}, images = {}, labels = {};
        fields.concat(['Database']).forEach(function (f) {
            aliases[f] = f;
            images[f] = f === 'Figure' ? 'ExternalResource' : 'TextEdit';
            labels[f] = f === 'Figure' || f === 'Database' || f === 'Figure credit' ? 'no label' : 'header label - always visible';
        });
        ['_name', '_technology', '_phase', '_hidden'].forEach(function (f) {
            labels[f] = 'hidden field';
        });
        layer.set('fieldAliases', aliases);
        layer.set('fieldImages', images);
        layer.set('fieldLabels', labels);

        var features = [];
        db.rows.forEach(function (row) {
            var lat = parseFloat(row['Latitude']);
            var lon = parseFloat(row['Longitude']);
            if (isNaN(lat) || isNaN(lon)) {
                console.warn('Skipping ' + row['Name'] + ': no coordinates');
                return;
            }
            var props = {
                geometry: new ol.geom.Point(ol.proj.fromLonLat([lon, lat])),
                _name: row['Name'],
                _technology: row['Technology'],
                _phase: row['Phase'],
                _hidden: false
            };
            var dbLink = '<a href="database.html?search=' + encodeURIComponent(row['Name']) +
                '">View in the database &rarr;</a>';
            // Popup rows follow insertion order: the link goes just before the photo.
            fields.forEach(function (f) {
                if (f === 'Figure') props['Database'] = dbLink;
                if (f === 'Figure credit') {
                    var credit = WEC.creditHtml(row);
                    if (credit) props[f] = credit;
                } else if (row[f]) {
                    props[f] = displayValue(f, row[f]);
                }
            });
            if (!props['Database']) props['Database'] = dbLink;
            features.push(new ol.Feature(props));
        });
        source.addFeatures(features);
        return features;
    }

    function addFilterControl(features, rows) {
        var el = document.createElement('div');
        el.className = 'wec-filter ol-control';
        var html = '';
        FILTERS.forEach(function (col) {
            var values = new Set();
            rows.forEach(function (r) { WEC.splitList(r[col]).forEach(function (v) { values.add(v); }); });
            html += '<label><span>' + esc(col) + '</span><select data-column="' + esc(col) + '"><option value="">All</option>' +
                Array.from(values).sort().map(function (v) {
                    return '<option value="' + esc(v) + '">' + esc(v) + '</option>';
                }).join('') + '</select></label>';
        });
        html += '<span class="wec-count" aria-live="polite"></span>';
        el.innerHTML = html;

        var key = { 'Technology': '_technology', 'Phase': '_phase' };
        function apply() {
            var state = {};
            el.querySelectorAll('select').forEach(function (s) { state[s.dataset.column] = s.value; });
            var shown = 0;
            features.forEach(function (f) {
                var visible = Object.keys(state).every(function (col) {
                    return !state[col] || WEC.splitList(f.get(key[col])).indexOf(state[col]) !== -1;
                });
                f.set('_hidden', !visible);
                if (visible) shown++;
            });
            el.querySelector('.wec-count').textContent = 'Showing ' + shown + ' of ' + features.length;
            // Close a popup that may belong to a now-hidden project.
            container.style.display = 'none';
        }
        el.addEventListener('change', apply);
        map.addControl(new ol.control.Control({ element: el, target: 'top-left-container' }));
        // Filters first, above the zoom buttons.
        var box = document.getElementById('top-left-container');
        box.insertBefore(el, box.firstChild);
        apply();
    }

    function openFeaturePopup(feature) {
        var coord = feature.getGeometry().getCoordinates();
        popupContent = '<ul><li><table><a><b>' + layer.get('popuplayertitle') + '</b></a>' +
            createPopupField(feature, feature.getKeys(), layer) + '</table></li></ul>';
        popupCoord = coord;
        featuresPopupActive = true;
        updatePopup();
    }

    WEC.load().then(function (db) {
        var features = buildFeatures(db);
        addFilterControl(features, db.rows);

        var site = new URLSearchParams(location.search).get('site');
        var target = site && features.filter(function (f) { return f.get('_name') === site; })[0];
        if (target) {
            // Place the project low in the view so the popup above it is not cut off.
            var view = map.getView();
            var size = map.getSize();
            view.setZoom(15);
            view.centerOn(target.getGeometry().getCoordinates(), size, [size[0] / 2, size[1] * 0.85]);
            openFeaturePopup(target);
        } else if (features.length) {
            map.getView().fit(source.getExtent(), { padding: [80, 80, 80, 80], maxZoom: 6 });
        }
        document.getElementById('map').dataset.loaded = features.length;
    }).catch(function (err) {
        console.error(err);
        alert('The map data could not be loaded. Please try again later.');
    });
})();
