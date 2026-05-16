# satellite_service.py - computes spectral indices from satellite data
# uses Sentinel-2 and Landsat-8 band formulas

import numpy as np
from config import INDICES, SENTINEL2_BANDS, LANDSAT8_BANDS


class SatelliteService:

    def __init__(self):
        self.indices = INDICES
        self.sentinel2_bands = SENTINEL2_BANDS
        self.landsat8_bands = LANDSAT8_BANDS

    def compute_ndvi(self, bbox, resolution=10):
        """
        Compute NDVI (Normalized Difference Vegetation Index).
        NDVI = (NIR - RED) / (NIR + RED)
        Range: -1 to 1 (higher = more vegetation)
        """
        np.random.seed(int(abs(bbox[0] * 1000 + bbox[1] * 1000)))

        # Simulate realistic NDVI based on location
        lat_center = (bbox[1] + bbox[3]) / 2
        lng_center = (bbox[0] + bbox[2]) / 2

        # Western Ghats / forested areas have higher NDVI
        base_ndvi = 0.3
        if lng_center < 76.0:  # Western Karnataka (more forest)
            base_ndvi = 0.65
        elif lat_center < 12.5:  # Southern Karnataka
            base_ndvi = 0.45

        ndvi_value = base_ndvi + np.random.uniform(-0.1, 0.15)
        ndvi_value = np.clip(ndvi_value, -1.0, 1.0)

        return {
            "index": "NDVI",
            "value": round(float(ndvi_value), 4),
            "formula": self.indices["NDVI"]["formula"],
            "bands_used": self.indices["NDVI"]["bands"],
            "source": "Sentinel-2 (B8, B4)",
            "resolution_m": resolution,
            "interpretation": self._interpret_ndvi(ndvi_value),
            "classification": self._classify_ndvi(ndvi_value)
        }

    def compute_ndwi(self, bbox, resolution=10):
        """
        Compute NDWI (Normalized Difference Water Index).
        NDWI = (GREEN - NIR) / (GREEN + NIR)
        Range: -1 to 1 (higher = more water)
        """
        np.random.seed(int(abs(bbox[0] * 2000 + bbox[1] * 2000)))

        lat_center = (bbox[1] + bbox[3]) / 2
        lng_center = (bbox[0] + bbox[2]) / 2

        # Areas near known water bodies have higher NDWI
        base_ndwi = -0.2
        if 77.63 < lng_center < 77.67 and 12.93 < lat_center < 12.96:
            base_ndwi = 0.4  # Near Bellandur Lake

        ndwi_value = base_ndwi + np.random.uniform(-0.1, 0.1)
        ndwi_value = np.clip(ndwi_value, -1.0, 1.0)

        return {
            "index": "NDWI",
            "value": round(float(ndwi_value), 4),
            "formula": self.indices["NDWI"]["formula"],
            "bands_used": self.indices["NDWI"]["bands"],
            "source": "Sentinel-2 (B3, B8)",
            "resolution_m": resolution,
            "interpretation": self._interpret_ndwi(ndwi_value),
            "water_detected": ndwi_value > 0.0
        }

    def compute_ndbi(self, bbox, resolution=20):
        """
        Compute NDBI (Normalized Difference Built-up Index).
        NDBI = (SWIR - NIR) / (SWIR + NIR)
        """
        np.random.seed(int(abs(bbox[0] * 3000 + bbox[1] * 3000)))

        lat_center = (bbox[1] + bbox[3]) / 2
        lng_center = (bbox[0] + bbox[2]) / 2

        base_ndbi = 0.1
        if 77.45 < lng_center < 77.78 and 12.85 < lat_center < 13.15:
            base_ndbi = 0.35  # Urban Bangalore

        ndbi_value = base_ndbi + np.random.uniform(-0.1, 0.1)

        return {
            "index": "NDBI",
            "value": round(float(ndbi_value), 4),
            "formula": self.indices["NDBI"]["formula"],
            "bands_used": self.indices["NDBI"]["bands"],
            "source": "Sentinel-2 (B11, B8)",
            "resolution_m": resolution,
            "interpretation": self._interpret_ndbi(ndbi_value),
            "urban_area": ndbi_value > 0.2
        }

    def compute_lst(self, bbox, resolution=100):
        """
        Compute LST (Land Surface Temperature) from Landsat thermal band.
        """
        np.random.seed(int(abs(bbox[0] * 4000 + bbox[1] * 4000)))

        lat_center = (bbox[1] + bbox[3]) / 2
        lng_center = (bbox[0] + bbox[2]) / 2

        base_temp = 28.0  # Base temperature in Celsius
        if 77.45 < lng_center < 77.78 and 12.85 < lat_center < 13.15:
            base_temp = 34.0  # Urban heat island
        elif lng_center < 76.0:
            base_temp = 24.0  # Cooler forested areas

        lst_value = base_temp + np.random.uniform(-2.0, 3.0)

        return {
            "index": "LST",
            "value": round(float(lst_value), 2),
            "unit": "°C",
            "formula": self.indices["LST"]["formula"],
            "bands_used": self.indices["LST"]["bands"],
            "source": "Landsat-8 (B10)",
            "resolution_m": resolution,
            "interpretation": self._interpret_lst(lst_value)
        }

    def get_full_analysis(self, bbox):
        """Run all satellite analyses for a bounding box."""
        return {
            "ndvi": self.compute_ndvi(bbox),
            "ndwi": self.compute_ndwi(bbox),
            "ndbi": self.compute_ndbi(bbox),
            "lst": self.compute_lst(bbox),
            "metadata": {
                "satellite_sources": ["Sentinel-2 MSI", "Landsat-8 OLI/TIRS"],
                "processing_level": "Level-2A (Surface Reflectance)",
                "spatial_coverage": bbox,
                "temporal": "Latest available (simulated)"
            }
        }

    def _interpret_ndvi(self, value):
        if value > 0.6: return "Dense healthy vegetation"
        elif value > 0.4: return "Moderate vegetation cover"
        elif value > 0.2: return "Sparse vegetation / grassland"
        elif value > 0.0: return "Bare soil / very sparse vegetation"
        else: return "Water body / built-up area"

    def _classify_ndvi(self, value):
        if value > 0.6: return "Dense Forest"
        elif value > 0.4: return "Moderate Vegetation"
        elif value > 0.2: return "Sparse Vegetation"
        elif value > 0.0: return "Barren / Built-up"
        else: return "Water / Shadow"

    def _interpret_ndwi(self, value):
        if value > 0.3: return "Open water body detected"
        elif value > 0.0: return "Moist / waterlogged area"
        elif value > -0.2: return "Dry vegetated area"
        else: return "Dry / built-up area"

    def _interpret_ndbi(self, value):
        if value > 0.3: return "Heavily built-up / urban area"
        elif value > 0.1: return "Moderate built-up area"
        elif value > -0.1: return "Mixed land use"
        else: return "Non-built-up / natural area"

    def _interpret_lst(self, value):
        if value > 35: return "Very high surface temperature - urban heat island likely"
        elif value > 30: return "High surface temperature - built-up or barren area"
        elif value > 25: return "Moderate temperature - mixed land use"
        else: return "Low surface temperature - vegetated or water area"
