/* Marker colour for each value of the 'Technology' column in data.csv.
 * A cell with several technologies uses the key with ';' between them,
 * e.g. 'Multi-reservoir OTD;OWC'. Technologies not listed here are drawn grey,
 * and scripts/validate_data.py / tests check that every value has a colour.
 */
var WEC_TECH_COLOURS = {
    'OWC': 'rgba(33,159,237,1.0)',
    'OTD': 'rgba(98,56,234,1.0)',
    'Single-reservoir OTD': 'rgba(113,209,163,1.0)',
    'Multi-reservoir OTD': 'rgba(224,22,207,1.0)',
    'Multi-reservoir OTD;OWC': 'rgba(207,88,94,1.0)',
    'Multiple oscillating bodies': 'rgba(226,195,72,1.0)'
};
var WEC_DEFAULT_COLOUR = 'rgba(150,150,150,1.0)';

var size = 0;
var wecStyleCache = {};

function wecTechKey(value) {
    return (value || '').split(';').map(function (s) { return s.trim(); }).filter(Boolean).join(';');
}

var style_WECintegratedBreakwaters_2 = function (feature, resolution) {
    // Features hidden by the map filters are not drawn (and cannot be clicked).
    if (feature.get('_hidden')) {
        return [];
    }
    var colour = WEC_TECH_COLOURS[wecTechKey(feature.get('_technology'))] || WEC_DEFAULT_COLOUR;
    if (!wecStyleCache[colour]) {
        wecStyleCache[colour] = [new ol.style.Style({
            image: new ol.style.Circle({
                radius: 8.0 + size,
                stroke: new ol.style.Stroke({ color: 'rgba(35,35,35,1.0)', width: 1 }),
                fill: new ol.style.Fill({ color: colour })
            })
        })];
    }
    return wecStyleCache[colour];
};
