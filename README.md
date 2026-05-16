# KGIS Land Safety Validation System

A web-based system that validates land parcels in Karnataka against multiple spatial layers (water bodies, forests, eco-sensitive zones, restricted lands) using KGIS data and satellite imagery analysis.

## What it does

- Takes a survey number or coordinates as input
- Checks the parcel against KGIS spatial layers for overlaps
- Computes satellite indices (NDVI, NDWI, NDBI, LST) from Sentinel-2 and Landsat data
- Classifies risk level (LOW / MEDIUM / HIGH) using a Random Forest model
- Shows results on an interactive map with layer overlays
- Generates a detailed safety report with charts and explanations

## Tech Stack

- **Backend:** Python, Flask, GeoPandas, Shapely, scikit-learn
- **Frontend:** HTML/CSS/JS, Leaflet.js, Chart.js
- **Data Sources:** KGIS Portal, OpenStreetMap, Sentinel-2, Landsat-8

## Project Structure

```
KGIS-Land-Safety-AI/
├── backend/
│   ├── app.py                  # Flask API server
│   ├── config.py               # Settings and thresholds
│   ├── data_acquisition.py     # Script to download real data from OSM
│   ├── requirements.txt
│   ├── data/                   # GeoJSON data files
│   │   ├── karnataka_waterbodies.geojson
│   │   ├── karnataka_forests.geojson
│   │   ├── karnataka_ecosensitive.geojson
│   │   ├── karnataka_restricted.geojson
│   │   ├── karnataka_districts.geojson
│   │   └── sample_parcels.geojson
│   └── services/
│       ├── kgis_service.py         # KGIS data and parcel lookups
│       ├── satellite_service.py    # Spectral index computation
│       ├── spatial_validator.py    # Overlap detection engine
│       ├── risk_classifier.py      # Random Forest classifier
│       └── report_generator.py     # Report builder
├── frontend/
│   ├── index.html
│   ├── css/styles.css
│   └── js/
│       ├── app.js
│       ├── map.js
│       ├── charts.js
│       ├── analysis.js
│       └── report.js
└── README.md
```

## Setup

```bash
# create virtual environment
python3 -m venv venv
source venv/bin/activate

# install dependencies
pip install -r backend/requirements.txt

# (optional) download fresh data from OpenStreetMap
python backend/data_acquisition.py --all

# start the server
python backend/app.py
```

Then open http://localhost:5000 in your browser.

## Data Sources

| Layer | Source | Format |
|-------|--------|--------|
| Water Bodies | OpenStreetMap Overpass API | GeoJSON |
| Forests | OpenStreetMap + WDPA | GeoJSON |
| Eco-Sensitive Zones | MoEFCC guidelines (buffered) | GeoJSON |
| Restricted Lands | OpenStreetMap | GeoJSON |
| Districts | OpenStreetMap | GeoJSON |
| Satellite Imagery | Sentinel-2, Landsat-8 | Simulated |

For manual downloads:
- KGIS Portal: https://kgis.ksrsac.in/kgis/downloads.aspx
- Bhuvan (ISRO): https://bhuvan-app1.nrsc.gov.in/thematic/thematic/index.php
- Copernicus: https://dataspace.copernicus.eu/
- USGS EarthExplorer: https://earthexplorer.usgs.gov/

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/validate` | POST | Run land validation |
| `/api/layers` | GET | List available layers |
| `/api/layers/<name>` | GET | Get layer GeoJSON |
| `/api/satellite/<type>` | POST | Get satellite analysis |

## Sample Parcels

| Survey No | Expected Risk | Location |
|-----------|--------------|----------|
| SY-1234/A | LOW | Mysuru |
| SY-5678/B | MEDIUM | Bengaluru Rural |
| SY-9012/C | HIGH | Bengaluru Urban |
| SY-3456/D | HIGH | Kodagu |
| SY-7890/E | LOW | Dharwad |

## Legal References

- Karnataka Lake Conservation Act, 2014
- Forest Conservation Act, 1980
- Environment Protection Act, 1986
- Land Acquisition Act, 2013
