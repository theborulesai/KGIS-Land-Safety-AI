# Flask backend for KGIS Land Safety System
# Handles API routes and serves the frontend

import os
import json
import numpy as np
from flask import Flask, request, jsonify, send_from_directory
from flask.json.provider import DefaultJSONProvider
from flask_cors import CORS

from services.kgis_service import KGISService
from services.satellite_service import SatelliteService
from services.spatial_validator import SpatialValidator
from services.risk_classifier import RiskClassifier
from services.report_generator import ReportGenerator
from config import FLASK_HOST, FLASK_PORT, FLASK_DEBUG


# custom json handler for numpy types
class NumpyJSONProvider(DefaultJSONProvider):
    def default(self, o):
        if isinstance(o, (np.bool_,)):
            return bool(o)
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.floating,)):
            return float(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
        return super().default(o)


# setup flask
app = Flask(__name__, static_folder="../frontend", static_url_path="")
app.json_provider_class = NumpyJSONProvider
app.json = NumpyJSONProvider(app)
CORS(app)

# init all services
print("Starting KGIS Land Safety services...")
kgis_service = KGISService()
satellite_service = SatelliteService()
spatial_validator = SpatialValidator()
risk_classifier = RiskClassifier()
report_generator = ReportGenerator()
print("All services loaded.")


# --- Frontend routes ---

@app.route("/")
def serve_frontend():
    return send_from_directory(app.static_folder, "index.html")

@app.route("/<path:path>")
def serve_static(path):
    return send_from_directory(app.static_folder, path)


# --- API routes ---

@app.route("/api/health", methods=["GET"])
def health_check():
    return jsonify({
        "status": "healthy",
        "service": "KGIS Land Safety System",
        "version": "1.0.0",
        "layers_loaded": len(spatial_validator.layers),
    })


@app.route("/api/layers", methods=["GET"])
def get_layers():
    layers = kgis_service.get_layer_info()
    return jsonify({"layers": layers, "count": len(layers)})


@app.route("/api/layers/<layer_name>", methods=["GET"])
def get_layer_geojson(layer_name):
    geojson = kgis_service.get_layer_geojson(layer_name)
    if geojson is None:
        return jsonify({"error": f"Layer '{layer_name}' not found"}), 404
    return jsonify(geojson)


@app.route("/api/validate", methods=["POST"])
def validate_land():
    """Main validation endpoint - accepts survey number or coordinates"""
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body is required"}), 400

    survey_number = data.get("survey_number")
    latitude = data.get("latitude")
    longitude = data.get("longitude")

    if not survey_number and (latitude is None or longitude is None):
        return jsonify({
            "error": "Provide either 'survey_number' or both 'latitude' and 'longitude'"
        }), 400

    # step 1: find the parcel
    parcel_info = kgis_service.get_survey_parcel(
        survey_number=survey_number, lat=latitude, lng=longitude
    )

    if not parcel_info.get("found", False):
        return jsonify({
            "error": parcel_info.get("error", "Parcel not found"),
            "found": False
        }), 404

    # step 2: spatial validation against all layers
    validation_results = spatial_validator.run_full_validation(
        parcel_info["geometry"]
    )

    # step 3: satellite index analysis
    bbox = parcel_info["bbox"]
    satellite_data = satellite_service.get_full_analysis(bbox)

    # step 4: risk classification
    risk_classification = risk_classifier.classify_risk(
        validation_results, satellite_data
    )

    # step 5: generate explanations
    explanations = risk_classifier.generate_explanation(
        risk_classification, parcel_info
    )

    # step 6: build the report
    report = report_generator.generate_safety_report(
        parcel_info=parcel_info,
        validation_results=validation_results,
        risk_classification=risk_classification,
        satellite_data=satellite_data,
        explanations=explanations
    )

    return jsonify(report)


@app.route("/api/satellite/<analysis_type>", methods=["POST"])
def get_satellite_analysis(analysis_type):
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body with bbox required"}), 400

    bbox = data.get("bbox")
    if not bbox or len(bbox) != 4:
        return jsonify({"error": "bbox must be [minLng, minLat, maxLng, maxLat]"}), 400

    analysis_map = {
        "ndvi": satellite_service.compute_ndvi,
        "ndwi": satellite_service.compute_ndwi,
        "ndbi": satellite_service.compute_ndbi,
        "lst": satellite_service.compute_lst,
        "full": satellite_service.get_full_analysis,
    }

    func = analysis_map.get(analysis_type)
    if not func:
        return jsonify({"error": f"Unknown analysis type: {analysis_type}"}), 400

    result = func(bbox)
    return jsonify(result)


@app.route("/api/report/<report_id>", methods=["GET"])
def get_report(report_id):
    report = report_generator.get_report(report_id)
    if report is None:
        return jsonify({"error": "Report not found"}), 404
    return jsonify(report)


@app.route("/api/sample-parcels", methods=["GET"])
def get_sample_parcels():
    geojson = kgis_service.get_layer_geojson("parcels")
    return jsonify(geojson)


if __name__ == "__main__":
    print(f"\nKGIS Land Safety System")
    print(f"Running at http://localhost:{FLASK_PORT}\n")
    app.run(host=FLASK_HOST, port=FLASK_PORT, debug=FLASK_DEBUG)
