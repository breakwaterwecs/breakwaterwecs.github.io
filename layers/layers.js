ol.proj.proj4.register(proj4);
var wms_layers = [];

var lyr_ESRI_0 = new ol.layer.Tile({
    'title': 'ESRI',
    'opacity': 1.000000,
    source: new ol.source.XYZ({
        attributions: 'Imagery &copy; <a href="https://www.esri.com/" target="_blank" rel="noopener">Esri</a> ' +
            '&mdash; Source: Esri, Maxar, Earthstar Geographics, and the GIS User Community',
        url: 'https://server.arcgisonline.com/arcgis/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
    })
});

var lyr_ESRIBoundariesPlaces_1 = new ol.layer.Tile({
    'title': 'ESRI Boundaries&Places',
    'opacity': 1.000000,
    source: new ol.source.XYZ({
        attributions: 'Boundaries &amp; places &copy; Esri',
        url: 'https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}'
    })
});

// The WEC points are read from data.csv by resources/map-data.js once the
// map has been created; this source starts empty.
var jsonSource_WECintegratedBreakwaters_2 = new ol.source.Vector({});

// Legend built from the same colours the markers use
// (styles/WECintegratedBreakwaters_2_style.js).
function wecLegendHtml() {
    return 'WEC-integrated breakwaters<br />' + Object.keys(WEC_TECH_COLOURS).map(function (tech) {
        return '<span class="wec-legend-dot" style="background:' + WEC_TECH_COLOURS[tech] + '"></span> ' +
            tech.replace(/;/g, ' + ');
    }).join('<br />');
}

var lyr_WECintegratedBreakwaters_2 = new ol.layer.Vector({
    declutter: false,
    source: jsonSource_WECintegratedBreakwaters_2,
    style: style_WECintegratedBreakwaters_2,
    popuplayertitle: "WEC-integrated breakwater",
    interactive: true,
    title: wecLegendHtml()
});

lyr_ESRI_0.setVisible(true);
lyr_ESRIBoundariesPlaces_1.setVisible(true);
lyr_WECintegratedBreakwaters_2.setVisible(true);
var layersList = [lyr_ESRI_0, lyr_ESRIBoundariesPlaces_1, lyr_WECintegratedBreakwaters_2];

// Popup field settings are filled in by resources/map-data.js from the CSV header.
lyr_WECintegratedBreakwaters_2.set('fieldAliases', {});
lyr_WECintegratedBreakwaters_2.set('fieldImages', {});
lyr_WECintegratedBreakwaters_2.set('fieldLabels', {});
