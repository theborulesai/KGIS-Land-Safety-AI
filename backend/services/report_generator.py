# report_generator.py - builds the final safety report from analysis results

import datetime
import hashlib
import json


class ReportGenerator:

    def __init__(self):
        self.reports = {}  # In-memory report storage

    def generate_safety_report(self, parcel_info, validation_results,
                                risk_classification, satellite_data,
                                explanations):
        report_id = self._generate_report_id(parcel_info)
        timestamp = datetime.datetime.now().isoformat()

        report = {
            "report_id": report_id,
            "generated_at": timestamp,
            "version": "1.0",

            # ── Parcel Information ──
            "parcel": {
                "survey_number": parcel_info.get("survey_no", "N/A"),
                "district": parcel_info.get("district", "N/A"),
                "taluk": parcel_info.get("taluk", "N/A"),
                "village": parcel_info.get("village", "N/A"),
                "area_acres": parcel_info.get("area_acres", 0),
                "centroid": parcel_info.get("centroid", [0, 0]),
                "geometry": parcel_info.get("geometry", None),
                "source": parcel_info.get("source", "N/A"),
            },

            # ── Risk Classification ──
            "risk": {
                "level": risk_classification.get("risk_level", "UNKNOWN"),
                "confidence": risk_classification.get("confidence", 0),
                "probabilities": risk_classification.get("probabilities", {}),
                "override_applied": risk_classification.get("override_applied", False),
                "override_reason": risk_classification.get("override_reason", None),
                "model_info": risk_classification.get("model_info", {}),
            },

            # ── Spatial Validation Results ──
            "validation": {
                "waterbodies": self._format_layer_result(
                    validation_results.get("waterbodies", {}), "Water Bodies & Lakes"
                ),
                "forests": self._format_layer_result(
                    validation_results.get("forests", {}), "Forest Boundaries"
                ),
                "ecosensitive": self._format_layer_result(
                    validation_results.get("ecosensitive", {}), "Eco-Sensitive Zones"
                ),
                "restricted": self._format_layer_result(
                    validation_results.get("restricted", {}), "Restricted Lands"
                ),
                "summary": validation_results.get("summary", {}),
            },

            # ── Risk Factors ──
            "risk_factors": risk_classification.get("risk_factors", []),

            # ── Satellite Analysis ──
            "satellite": satellite_data if satellite_data else {},

            # ── Explainable Insights ──
            "insights": explanations,

            # ── Feature Importance ──
            "feature_importance": risk_classification.get("feature_importance", {}),

            # ── Metadata ──
            "metadata": {
                "data_sources": [
                    "KGIS (Karnataka GIS) - kgis.ksrsac.in",
                    "Sentinel-2 MSI (Copernicus)",
                    "Landsat-8 OLI/TIRS (USGS)",
                    "MoEFCC ESZ Notifications",
                    "Karnataka Revenue Department Records"
                ],
                "analysis_engine": "GeoPandas + Shapely",
                "model": "Random Forest Classifier (scikit-learn)",
                "crs": "EPSG:4326 (WGS84) / EPSG:32643 (UTM 43N)",
                "disclaimer": explanations.get("disclaimer", ""),
            }
        }

        # Store report
        self.reports[report_id] = report
        return report

    def _format_layer_result(self, result, display_name):
        if not result.get("checked", False):
            return {
                "display_name": display_name,
                "status": "NOT_CHECKED",
                "message": result.get("error", "Layer not available")
            }

        status = "FLAGGED" if result.get("has_overlap", False) else "CLEAR"
        if not result.get("has_overlap") and result.get("nearest_distance_m", 9999) < 200:
            status = "WARNING"

        return {
            "display_name": display_name,
            "status": status,
            "has_overlap": result.get("has_overlap", False),
            "overlap_count": result.get("overlap_count", 0),
            "total_overlap_sqm": result.get("total_overlap_sqm", 0),
            "total_overlap_percentage": result.get("total_overlap_percentage", 0),
            "parcel_area_sqm": result.get("parcel_area_sqm", 0),
            "nearest_distance_m": result.get("nearest_distance_m", 0),
            "nearest_feature": result.get("nearest_feature", None),
            "overlapping_features": result.get("overlapping_features", []),
        }

    def get_report(self, report_id):
        """Retrieve a previously generated report."""
        return self.reports.get(report_id, None)

    def _generate_report_id(self, parcel_info):
        """Generate a unique report ID."""
        data = json.dumps(parcel_info, sort_keys=True, default=str)
        hash_val = hashlib.md5(data.encode()).hexdigest()[:8]
        ts = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
        return f"RPT-{ts}-{hash_val.upper()}"
