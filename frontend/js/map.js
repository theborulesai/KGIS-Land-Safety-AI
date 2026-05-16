// map.js - leaflet map with KGIS layer overlays

const MapController = (() => {
    let map = null;
    const layerGroups = {};
    let parcelLayer = null;

    const LAYER_STYLES = {
        waterbodies: { color: '#0099ff', fillColor: '#0099ff', fillOpacity: 0.25, weight: 2 },
        forests:     { color: '#00b894', fillColor: '#00b894', fillOpacity: 0.2, weight: 2 },
        ecosensitive:{ color: '#e056a0', fillColor: '#e056a0', fillOpacity: 0.12, weight: 1.5, dashArray: '6,4' },
        restricted:  { color: '#ff6347', fillColor: '#ff6347', fillOpacity: 0.2, weight: 2, dashArray: '4,4' },
        districts:   { color: '#4a5568', fillColor: 'transparent', fillOpacity: 0, weight: 1.5, dashArray: '8,6' },
    };

    const RISK_COLORS = { LOW: '#2ed573', MEDIUM: '#ffa502', HIGH: '#ff4757' };

    function init() {
        map = L.map('map', {
            center: [12.9716, 77.5946],
            zoom: 11,
            zoomControl: true,
            attributionControl: true,
        });

        // Dark basemap
        L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
            attribution: '&copy; OpenStreetMap &copy; CARTO | KGIS Layers: kgis.ksrsac.in',
            maxZoom: 19
        }).addTo(map);

        // Initialize empty layer groups
        ['waterbodies','forests','ecosensitive','restricted','districts'].forEach(name => {
            layerGroups[name] = L.layerGroup().addTo(map);
        });

        loadAllLayers();
    }

    async function loadAllLayers() {
        const layers = ['waterbodies','forests','ecosensitive','restricted','districts'];
        for (const name of layers) {
            try {
                const resp = await fetch(`/api/layers/${name}`);
                if (!resp.ok) continue;
                const geojson = await resp.json();
                const style = LAYER_STYLES[name] || {};
                const geoLayer = L.geoJSON(geojson, {
                    style: () => style,
                    onEachFeature: (feature, layer) => {
                        const props = feature.properties;
                        let popup = `<div style="font-family:Inter,sans-serif;font-size:13px;">`;
                        popup += `<strong style="color:#00d4ff;">${props.name || 'Feature'}</strong><br>`;
                        if (props.type) popup += `Type: ${props.type}<br>`;
                        if (props.status) popup += `Status: ${props.status}<br>`;
                        if (props.district) popup += `District: ${props.district}<br>`;
                        if (props.area_sqkm) popup += `Area: ${props.area_sqkm} km²<br>`;
                        popup += `</div>`;
                        layer.bindPopup(popup);
                    }
                });
                layerGroups[name].addLayer(geoLayer);
            } catch (e) { console.warn(`Failed to load ${name}:`, e); }
        }
    }

    function showParcel(geometry, riskLevel) {
        if (parcelLayer) map.removeLayer(parcelLayer);
        const color = RISK_COLORS[riskLevel] || '#00d4ff';
        parcelLayer = L.geoJSON(geometry, {
            style: { color, fillColor: color, fillOpacity: 0.35, weight: 3 },
        }).addTo(map);
        map.fitBounds(parcelLayer.getBounds().pad(0.5), { animate: true, duration: 1.0 });
    }

    function toggleLayer(name) {
        if (!layerGroups[name]) return;
        if (map.hasLayer(layerGroups[name])) {
            map.removeLayer(layerGroups[name]);
        } else {
            map.addLayer(layerGroups[name]);
        }
    }

    function resetView() {
        map.setView([12.9716, 77.5946], 11, { animate: true });
    }

    return { init, showParcel, toggleLayer, resetView };
})();

// Global function for HTML onclick
function toggleLayer(name) { MapController.toggleLayer(name); }

document.addEventListener('DOMContentLoaded', () => { MapController.init(); });
