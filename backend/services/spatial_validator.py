# spatial_validator.py - checks parcel overlap with protected zones
# uses GeoPandas for spatial analysis

import os
import geopandas as gpd
from shapely.geometry import shape, mapping
from shapely.ops import nearest_points
from config import DATA_DIR, CRS_WGS84, CRS_UTM43N


class SpatialValidator:

    def __init__(self):
        self.layers = {}
        self._load_all_layers()

    def _load_all_layers(self):
        layer_files = {
            "waterbodies": "karnataka_waterbodies.geojson",
            "forests": "karnataka_forests.geojson",
            "ecosensitive": "karnataka_ecosensitive.geojson",
            "restricted": "karnataka_restricted.geojson",
        }

        for layer_name, filename in layer_files.items():
            filepath = os.path.join(DATA_DIR, filename)
            if os.path.exists(filepath):
                gdf = gpd.read_file(filepath)
                if gdf.crs is None:
                    gdf = gdf.set_crs(CRS_WGS84)
                self.layers[layer_name] = gdf

    def validate_against_waterbodies(self, parcel_geom):
        if "waterbodies" not in self.layers:
            return {"checked": False, "error": "Water bodies layer not loaded"}

        water_gdf = self.layers["waterbodies"]
        return self._check_overlap(parcel_geom, water_gdf, "waterbodies")

    def validate_against_forests(self, parcel_geom):
        if "forests" not in self.layers:
            return {"checked": False, "error": "Forest layer not loaded"}

        forest_gdf = self.layers["forests"]
        return self._check_overlap(parcel_geom, forest_gdf, "forests")

    def validate_against_ecosensitive(self, parcel_geom):
        if "ecosensitive" not in self.layers:
            return {"checked": False, "error": "Eco-sensitive layer not loaded"}

        eco_gdf = self.layers["ecosensitive"]
        return self._check_overlap(parcel_geom, eco_gdf, "ecosensitive")

    def validate_against_restricted(self, parcel_geom):
        if "restricted" not in self.layers:
            return {"checked": False, "error": "Restricted lands layer not loaded"}

        restricted_gdf = self.layers["restricted"]
        return self._check_overlap(parcel_geom, restricted_gdf, "restricted")

    def _check_overlap(self, parcel_geom, layer_gdf, layer_name):
        """
        Core overlap analysis between a parcel and a GIS layer.
        Returns overlap percentage, nearest distance, and intersecting features.
        """
        # Create GeoDataFrame from parcel geometry
        parcel_gdf = gpd.GeoDataFrame(
            geometry=[parcel_geom], crs=CRS_WGS84
        )

        # Project to UTM for accurate area/distance calculations
        parcel_utm = parcel_gdf.to_crs(CRS_UTM43N)
        layer_utm = layer_gdf.to_crs(CRS_UTM43N)

        parcel_area = parcel_utm.geometry.iloc[0].area  # square meters

        # Find intersecting features
        intersecting = layer_gdf[layer_gdf.intersects(parcel_geom)]

        overlapping_features = []
        total_overlap_area = 0.0

        if not intersecting.empty:
            for _, row in intersecting.iterrows():
                row_utm = gpd.GeoDataFrame(
                    geometry=[row.geometry], crs=CRS_WGS84
                ).to_crs(CRS_UTM43N).geometry.iloc[0]

                intersection = parcel_utm.geometry.iloc[0].intersection(row_utm)
                overlap_area = intersection.area
                total_overlap_area += overlap_area

                feature_info = {
                    "name": row.get("name", "Unknown"),
                    "type": row.get("type", "Unknown"),
                    "overlap_sqm": round(overlap_area, 2),
                    "overlap_percentage": round((overlap_area / parcel_area) * 100, 2) if parcel_area > 0 else 0,
                }

                # Add extra properties based on layer
                if "status" in row.index:
                    feature_info["status"] = row["status"]
                if "category" in row.index:
                    feature_info["category"] = row["category"]
                if "restrictions" in row.index:
                    feature_info["restrictions"] = row["restrictions"]
                if "district" in row.index:
                    feature_info["district"] = row["district"]

                overlapping_features.append(feature_info)

        # Calculate nearest distance if no direct overlap
        nearest_distance = 0.0
        nearest_feature_name = None
        if intersecting.empty and not layer_utm.empty:
            min_dist = float("inf")
            for _, row in layer_utm.iterrows():
                dist = parcel_utm.geometry.iloc[0].distance(row.geometry)
                if dist < min_dist:
                    min_dist = dist
                    nearest_feature_name = row.get("name", "Unknown")
            nearest_distance = round(min_dist, 2)

        total_overlap_pct = round((total_overlap_area / parcel_area) * 100, 2) if parcel_area > 0 else 0

        return {
            "checked": True,
            "layer": layer_name,
            "has_overlap": len(overlapping_features) > 0,
            "overlap_count": len(overlapping_features),
            "total_overlap_sqm": round(total_overlap_area, 2),
            "total_overlap_percentage": total_overlap_pct,
            "parcel_area_sqm": round(parcel_area, 2),
            "nearest_distance_m": nearest_distance if not overlapping_features else 0,
            "nearest_feature": nearest_feature_name,
            "overlapping_features": overlapping_features,
        }

    def run_full_validation(self, parcel_geometry_dict):
        """
        Run complete multi-layer spatial validation.
        Accepts GeoJSON geometry dict, returns structured validation results.
        """
        parcel_geom = shape(parcel_geometry_dict)

        # Make geometry valid if needed
        if not parcel_geom.is_valid:
            parcel_geom = parcel_geom.buffer(0)

        results = {
            "waterbodies": self.validate_against_waterbodies(parcel_geom),
            "forests": self.validate_against_forests(parcel_geom),
            "ecosensitive": self.validate_against_ecosensitive(parcel_geom),
            "restricted": self.validate_against_restricted(parcel_geom),
        }

        # Summary
        total_flags = sum(1 for r in results.values() if r.get("has_overlap", False))
        results["summary"] = {
            "total_layers_checked": len(results) - 1,
            "total_flags_raised": total_flags,
            "all_clear": total_flags == 0,
        }

        return results
