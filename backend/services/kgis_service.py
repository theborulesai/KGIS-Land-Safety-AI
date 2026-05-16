# kgis_service.py - handles KGIS data and parcel lookups

import json
import os
import requests
import geopandas as gpd
from shapely.geometry import box, Point, shape, mapping
from config import DATA_DIR, KGIS_WMS_BASE_URL, WMS_LAYERS, CRS_WGS84, KARNATAKA_BBOX


class KGISService:

    def __init__(self):
        self.data_dir = DATA_DIR
        self._parcels_gdf = None
        self._load_sample_parcels()

    def _load_sample_parcels(self):
        parcel_path = os.path.join(self.data_dir, "sample_parcels.geojson")
        if os.path.exists(parcel_path):
            self._parcels_gdf = gpd.read_file(parcel_path)

    def get_layer_info(self):
        layers = []
        for layer_id, info in WMS_LAYERS.items():
            layers.append({
                "id": layer_id,
                "name": info["layers"],
                "description": info["description"],
                "url": info["url"],
                "source": "KGIS / KSRSAC"
            })

        # Add local validation layers
        local_layers = [
            {"id": "waterbodies", "name": "Water Bodies & Lakes", "description": "Lakes, reservoirs, rivers in Karnataka", "source": "KGIS + Local Dataset"},
            {"id": "forests", "name": "Forest Boundaries", "description": "National parks, wildlife sanctuaries, reserved forests", "source": "KGIS + Forest Survey"},
            {"id": "ecosensitive", "name": "Eco-Sensitive Zones", "description": "MoEFCC notified eco-sensitive zones and buffers", "source": "MoEFCC Notifications"},
            {"id": "restricted", "name": "Restricted Lands", "description": "Government-acquired, military, and heritage zones", "source": "Revenue Department"},
            {"id": "districts", "name": "District Boundaries", "description": "Karnataka administrative district boundaries", "source": "KGIS"},
        ]
        layers.extend(local_layers)
        return layers

    def get_layer_geojson(self, layer_name):
        file_map = {
            "waterbodies": "karnataka_waterbodies.geojson",
            "forests": "karnataka_forests.geojson",
            "ecosensitive": "karnataka_ecosensitive.geojson",
            "restricted": "karnataka_restricted.geojson",
            "districts": "karnataka_districts.geojson",
            "parcels": "sample_parcels.geojson",
        }

        filename = file_map.get(layer_name)
        if not filename:
            return None

        filepath = os.path.join(self.data_dir, filename)
        if not os.path.exists(filepath):
            return None

        with open(filepath, "r") as f:
            return json.load(f)

    def get_survey_parcel(self, survey_number=None, lat=None, lng=None):
        # look up a land parcel by survey number or coordinates
        if survey_number and self._parcels_gdf is not None:
            match = self._parcels_gdf[
                self._parcels_gdf["survey_no"].str.upper() == survey_number.upper()
            ]
            if not match.empty:
                row = match.iloc[0]
                return {
                    "found": True,
                    "source": "KGIS Local Database",
                    "survey_no": row["survey_no"],
                    "district": row["district"],
                    "taluk": row["taluk"],
                    "village": row["village"],
                    "area_acres": row["area_acres"],
                    "geometry": mapping(row.geometry),
                    "bbox": list(row.geometry.bounds),
                    "centroid": [row.geometry.centroid.y, row.geometry.centroid.x]
                }

        if lat is not None and lng is not None:
            # Create a parcel from coordinates (generate a ~100m x 100m plot)
            lat, lng = float(lat), float(lng)

            # Validate coordinates are within Karnataka
            if not (KARNATAKA_BBOX[1] <= lat <= KARNATAKA_BBOX[3] and
                    KARNATAKA_BBOX[0] <= lng <= KARNATAKA_BBOX[2]):
                return {
                    "found": False,
                    "error": "Coordinates are outside Karnataka boundary"
                }

            # Generate a small parcel polygon (~100m x 100m)
            offset = 0.0005  # ~55m at this latitude
            parcel_geom = box(lng - offset, lat - offset, lng + offset, lat + offset)

            # Check if point falls within any known parcel
            if self._parcels_gdf is not None:
                point = Point(lng, lat)
                for _, row in self._parcels_gdf.iterrows():
                    if row.geometry.contains(point):
                        return {
                            "found": True,
                            "source": "KGIS Coordinate Match",
                            "survey_no": row["survey_no"],
                            "district": row["district"],
                            "taluk": row["taluk"],
                            "village": row["village"],
                            "area_acres": row["area_acres"],
                            "geometry": mapping(row.geometry),
                            "bbox": list(row.geometry.bounds),
                            "centroid": [lat, lng]
                        }

            # Generate parcel from coordinates
            return {
                "found": True,
                "source": "Coordinate-based Generation",
                "survey_no": f"GEN-{int(lat*1000)}-{int(lng*1000)}",
                "district": self._get_nearest_district(lat, lng),
                "taluk": "Auto-detected",
                "village": "Auto-detected",
                "area_acres": round(parcel_geom.area * 12365.0, 2),
                "geometry": mapping(parcel_geom),
                "bbox": list(parcel_geom.bounds),
                "centroid": [lat, lng]
            }

        return {"found": False, "error": "No survey number or coordinates provided"}

    def _get_nearest_district(self, lat, lng):
        districts_path = os.path.join(self.data_dir, "karnataka_districts.geojson")
        if os.path.exists(districts_path):
            districts = gpd.read_file(districts_path)
            point = Point(lng, lat)
            for _, row in districts.iterrows():
                if row.geometry.contains(point):
                    return row["name"]
        return "Karnataka"

    def get_wms_tile_url(self, layer_type="administrative"):
        # returns WMS tile URL for leaflet integration
        return {
            "url": f"{KGIS_WMS_BASE_URL}",
            "layers": WMS_LAYERS.get(layer_type, {}).get("layers", ""),
            "format": "image/png",
            "transparent": True,
            "version": "1.1.1",
            "srs": CRS_WGS84
        }
