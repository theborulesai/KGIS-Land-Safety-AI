# config.py - Settings for KGIS Land Safety System

import os

# paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

# KGIS WMS endpoints
KGIS_WMS_BASE_URL = "https://kgis.ksrsac.in/kgis/"
KGIS_WMS_ENDPOINT = "https://kgis.ksrsac.in/kgis/kmz.aspx"

WMS_LAYERS = {
    "administrative": {
        "url": "https://kgis.ksrsac.in/kgis/",
        "layers": "karnataka_boundary,district_boundary,taluk_boundary",
        "description": "Administrative boundaries (State, District, Taluk)"
    },
    "waterbodies": {
        "url": "https://kgis.ksrsac.in/kgis/",
        "layers": "waterbodies,lakes,rivers",
        "description": "Water bodies, lakes, and river networks"
    },
    "forest": {
        "url": "https://kgis.ksrsac.in/kgis/",
        "layers": "forest_cover,reserved_forest",
        "description": "Forest cover and reserved forest areas"
    },
    "landuse": {
        "url": "https://kgis.ksrsac.in/kgis/",
        "layers": "land_use_land_cover",
        "description": "Land Use / Land Cover classification"
    }
}

# Sentinel-2 band info (10m resolution)
SENTINEL2_BANDS = {
    "B2": "Blue (490nm)",
    "B3": "Green (560nm)",
    "B4": "Red (665nm)",
    "B8": "NIR (842nm)",
    "B11": "SWIR (1610nm)",
    "B12": "SWIR (2190nm)"
}

# Landsat-8 band info (30m resolution)
LANDSAT8_BANDS = {
    "B2": "Blue",
    "B3": "Green",
    "B4": "Red",
    "B5": "NIR",
    "B6": "SWIR1",
    "B7": "SWIR2",
    "B10": "Thermal"
}

# spectral index formulas
INDICES = {
    "NDVI": {"formula": "(NIR - RED) / (NIR + RED)", "bands": ["B8", "B4"]},
    "NDWI": {"formula": "(GREEN - NIR) / (GREEN + NIR)", "bands": ["B3", "B8"]},
    "NDBI": {"formula": "(SWIR - NIR) / (SWIR + NIR)", "bands": ["B11", "B8"]},
    "LST": {"formula": "Brightness Temp from Thermal Band", "bands": ["B10"]}
}

# coordinate systems
CRS_WGS84 = "EPSG:4326"
CRS_UTM43N = "EPSG:32643"  # UTM Zone 43N for Karnataka

# Karnataka bounding box
KARNATAKA_BBOX = [74.0, 11.5, 78.6, 18.5]
KARNATAKA_CENTER = [12.9716, 77.5946]

# risk thresholds
RISK_THRESHOLDS = {
    "water_body_overlap": {"high": 5.0, "medium": 0.5},
    "water_body_proximity": {"high": 30, "medium": 100},
    "forest_overlap": {"high": 1.0, "medium": 0.0},
    "forest_proximity": {"high": 50, "medium": 200},
    "ecosensitive_overlap": {"high": 0.0},
    "ecosensitive_proximity": {"high": 100, "medium": 500},
    "restricted_overlap": {"high": 0.0}
}

RISK_WEIGHTS = {
    "water_body": 0.25,
    "forest": 0.30,
    "ecosensitive": 0.25,
    "restricted": 0.20
}

# legal references for Karnataka
LEGAL_REFERENCES = {
    "water_body": {
        "act": "Karnataka Lake Conservation and Development Authority Act, 2014",
        "rule": "No construction within 75m of lake boundary",
        "penalty": "Demolition of unauthorized construction + fine"
    },
    "forest": {
        "act": "Forest Conservation Act, 1980 (amended 2023)",
        "rule": "Prior approval of Central Government required for diversion of forest land",
        "penalty": "Imprisonment up to 15 days + fine"
    },
    "ecosensitive": {
        "act": "Environment Protection Act, 1986",
        "rule": "ESZ notifications under EPA - restricted activities within buffer zones",
        "penalty": "Imprisonment up to 5 years + fine up to Rs 1 lakh"
    },
    "restricted": {
        "act": "Land Acquisition Act, 2013",
        "rule": "Government-acquired lands cannot be used for private purposes",
        "penalty": "Eviction + legal proceedings"
    }
}

# server settings
FLASK_HOST = "0.0.0.0"
FLASK_PORT = 5000
FLASK_DEBUG = True
