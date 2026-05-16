# risk_classifier.py - classifies land risk using Random Forest model

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from config import RISK_THRESHOLDS, RISK_WEIGHTS, LEGAL_REFERENCES


class RiskClassifier:

    RISK_LEVELS = ["LOW", "MEDIUM", "HIGH"]

    def __init__(self):
        self.model = None
        self.feature_names = [
            "water_overlap_pct", "water_distance_m",
            "forest_overlap_pct", "forest_distance_m",
            "ecosensitive_overlap_pct", "ecosensitive_distance_m",
            "restricted_overlap_pct", "restricted_distance_m",
            "ndvi_value", "ndwi_value"
        ]
        self._train_model()

    def _train_model(self):
        # train the model on synthetic data
        np.random.seed(42)
        n_samples = 600

        # Generate synthetic training data with balanced classes
        X = []
        y = []

        for i in range(n_samples):
            # Most parcels have 0 overlap — use zero-inflated distributions
            # 70% of parcels have zero overlap with any given layer
            water_overlap = 0.0 if np.random.random() < 0.7 else np.random.uniform(0.1, 30)
            water_dist = np.random.uniform(10, 5000) if water_overlap == 0 else 0.0
            forest_overlap = 0.0 if np.random.random() < 0.75 else np.random.uniform(0.1, 50)
            forest_dist = np.random.uniform(50, 10000) if forest_overlap == 0 else 0.0
            eco_overlap = 0.0 if np.random.random() < 0.8 else np.random.uniform(0.1, 100)
            eco_dist = np.random.uniform(100, 8000) if eco_overlap == 0 else 0.0
            restricted_overlap = 0.0 if np.random.random() < 0.85 else np.random.uniform(0.1, 100)
            restricted_dist = np.random.uniform(50, 10000) if restricted_overlap == 0 else 0.0
            ndvi = np.random.uniform(-0.1, 0.8)
            ndwi = np.random.uniform(-0.5, 0.5)

            features = [water_overlap, water_dist, forest_overlap, forest_dist,
                        eco_overlap, eco_dist, restricted_overlap, restricted_dist,
                        ndvi, ndwi]
            X.append(features)

            # Rule-based labeling for training
            risk_score = 0
            if water_overlap > 5:
                risk_score += 3
            elif water_overlap > 0.5:
                risk_score += 2
            elif water_overlap > 0:
                risk_score += 1

            if forest_overlap > 1:
                risk_score += 3
            elif forest_overlap > 0:
                risk_score += 2

            if eco_overlap > 0:
                risk_score += 3

            if restricted_overlap > 0:
                risk_score += 3

            if ndwi > 0.3:
                risk_score += 1

            if risk_score >= 3:
                y.append(2)  # HIGH
            elif risk_score >= 1:
                y.append(1)  # MEDIUM
            else:
                y.append(0)  # LOW

        X = np.array(X)
        y = np.array(y)

        self.model = RandomForestClassifier(
            n_estimators=100, max_depth=10, random_state=42
        )
        self.model.fit(X, y)

    def classify_risk(self, validation_results, satellite_data=None):
        # classify the risk based on validation results
        # Extract features from validation results
        features = self._extract_features(validation_results, satellite_data)
        feature_array = np.array([features])

        # ML prediction
        prediction = self.model.predict(feature_array)[0]
        raw_proba = self.model.predict_proba(feature_array)[0]

        # Build probability dict mapping class indices to RISK_LEVELS
        prob_dict = {"LOW": 0.0, "MEDIUM": 0.0, "HIGH": 0.0}
        for idx, cls in enumerate(self.model.classes_):
            prob_dict[self.RISK_LEVELS[cls]] = round(float(raw_proba[idx]) * 100, 1)

        risk_level = self.RISK_LEVELS[prediction]
        confidence = round(float(max(raw_proba)) * 100, 1)

        # Rule-based override for critical cases
        risk_level, override_reason = self._apply_rule_overrides(
            risk_level, validation_results
        )

        # Get feature importance
        importance = self._get_feature_importance()

        # Generate risk factors breakdown
        risk_factors = self._compute_risk_factors(validation_results)

        return {
            "risk_level": risk_level,
            "confidence": confidence,
            "probabilities": prob_dict,
            "override_applied": override_reason is not None,
            "override_reason": override_reason,
            "feature_importance": importance,
            "risk_factors": risk_factors,
            "model_info": {
                "algorithm": "Random Forest Classifier",
                "n_estimators": 100,
                "features_used": len(self.feature_names),
                "training_samples": 500
            }
        }

    def _extract_features(self, validation_results, satellite_data=None):
        # build feature vector from validation results
        features = []

        for layer in ["waterbodies", "forests", "ecosensitive", "restricted"]:
            result = validation_results.get(layer, {})
            overlap_pct = result.get("total_overlap_percentage", 0.0)
            distance = result.get("nearest_distance_m", 9999.0)
            if result.get("has_overlap", False):
                distance = 0.0
            features.extend([overlap_pct, distance])

        # Satellite features
        if satellite_data:
            features.append(satellite_data.get("ndvi", {}).get("value", 0.3))
            features.append(satellite_data.get("ndwi", {}).get("value", -0.2))
        else:
            features.extend([0.3, -0.2])

        return features

    def _apply_rule_overrides(self, ml_risk, validation_results):
        # override ML prediction for critical cases
        # Any forest overlap = at least MEDIUM
        forest = validation_results.get("forests", {})
        if forest.get("has_overlap", False) and ml_risk == "LOW":
            return "MEDIUM", "Forest boundary overlap detected"

        # Any eco-sensitive overlap = HIGH
        eco = validation_results.get("ecosensitive", {})
        if eco.get("has_overlap", False) and eco.get("total_overlap_percentage", 0) > 0:
            return "HIGH", "Eco-sensitive zone overlap is a critical violation"

        # Any restricted land overlap = HIGH
        restricted = validation_results.get("restricted", {})
        if restricted.get("has_overlap", False):
            return "HIGH", "Government/military restricted land overlap"

        # Water body direct overlap > 5% = HIGH
        water = validation_results.get("waterbodies", {})
        if water.get("total_overlap_percentage", 0) > 5:
            return "HIGH", "Significant water body encroachment detected"

        return ml_risk, None

    def _get_feature_importance(self):
        # get feature importance scores from model
        importances = self.model.feature_importances_
        result = {}
        for name, imp in zip(self.feature_names, importances):
            result[name] = round(float(imp) * 100, 2)
        return dict(sorted(result.items(), key=lambda x: x[1], reverse=True))

    def _compute_risk_factors(self, validation_results):
        # compute individual risk factor scores
        factors = []

        layer_configs = [
            ("waterbodies", "Water Bodies & Lakes", "water_body"),
            ("forests", "Forest Boundaries", "forest"),
            ("ecosensitive", "Eco-Sensitive Zones", "ecosensitive"),
            ("restricted", "Restricted Lands", "restricted"),
        ]

        for layer_key, display_name, legal_key in layer_configs:
            result = validation_results.get(layer_key, {})
            has_overlap = result.get("has_overlap", False)
            overlap_pct = result.get("total_overlap_percentage", 0)
            distance = result.get("nearest_distance_m", 9999)

            if has_overlap:
                severity = "HIGH" if overlap_pct > 5 else "MEDIUM"
                status = "FLAGGED"
            elif distance < 200:
                severity = "MEDIUM"
                status = "WARNING"
            else:
                severity = "LOW"
                status = "CLEAR"

            legal = LEGAL_REFERENCES.get(legal_key, {})

            factors.append({
                "layer": display_name,
                "layer_key": layer_key,
                "status": status,
                "severity": severity,
                "overlap_percentage": overlap_pct,
                "nearest_distance_m": distance if not has_overlap else 0,
                "legal_act": legal.get("act", "N/A"),
                "legal_rule": legal.get("rule", "N/A"),
                "legal_penalty": legal.get("penalty", "N/A"),
            })

        return factors

    def generate_explanation(self, risk_result, parcel_info):
        # generate plain english explanations for the report
        risk_level = risk_result["risk_level"]
        factors = risk_result["risk_factors"]

        explanations = []

        # Overall summary
        if risk_level == "HIGH":
            explanations.append(
                "⚠️ This land parcel has been classified as HIGH RISK for development. "
                "Critical violations have been detected that may prevent legal construction or land use."
            )
        elif risk_level == "MEDIUM":
            explanations.append(
                "⚡ This land parcel has been classified as MEDIUM RISK. "
                "Some concerns have been identified that require further investigation before proceeding."
            )
        else:
            explanations.append(
                "This land parcel has been classified as LOW RISK. "
                "No major violations detected. The land appears suitable for development subject to standard approvals."
            )

        # Per-factor explanations
        for factor in factors:
            if factor["status"] == "FLAGGED":
                if factor["layer_key"] == "waterbodies":
                    explanations.append(
                        f"🌊 WATER BODY ALERT: The parcel overlaps with a water body by {factor['overlap_percentage']:.1f}%. "
                        f"Under the {factor['legal_act']}, {factor['legal_rule'].lower()}. "
                        "Construction in lake beds or buffer zones is strictly prohibited and subject to demolition orders."
                    )
                elif factor["layer_key"] == "forests":
                    explanations.append(
                        f"🌲 FOREST ALERT: The parcel overlaps with a protected forest area by {factor['overlap_percentage']:.1f}%. "
                        f"The {factor['legal_act']} requires prior Central Government approval for any diversion of forest land. "
                        "Unauthorized activity in forest areas is a criminal offence."
                    )
                elif factor["layer_key"] == "ecosensitive":
                    explanations.append(
                        f"🦋 ECO-SENSITIVE ZONE ALERT: The parcel falls within a notified Eco-Sensitive Zone ({factor['overlap_percentage']:.1f}% overlap). "
                        f"Under the {factor['legal_act']}, regulated activities including mining, large-scale construction, and "
                        "commercial operations are restricted within ESZ boundaries."
                    )
                elif factor["layer_key"] == "restricted":
                    explanations.append(
                        f"🏛️ RESTRICTED LAND ALERT: The parcel overlaps with government-acquired or restricted land ({factor['overlap_percentage']:.1f}%). "
                        f"Under the {factor['legal_act']}, this land cannot be used for private purposes."
                    )
            elif factor["status"] == "WARNING":
                explanations.append(
                    f"⚡ PROXIMITY WARNING for {factor['layer']}: The nearest {factor['layer'].lower()} is "
                    f"{factor['nearest_distance_m']:.0f} meters away. While there is no direct overlap, "
                    "this proximity may require additional clearances or buffer zone compliance."
                )
            else:
                explanations.append(
                    f"{factor['layer']}: No issues detected. The parcel is safely distanced from this layer."
                )

        # Recommendations
        recommendations = []
        if risk_level == "HIGH":
            recommendations = [
                "Consult a legal expert specializing in land and environmental law",
                "File an RTI application to verify the exact boundaries of the restricted zone",
                "Do NOT proceed with any construction or land modification activities",
                "Consider alternative parcels that are not in conflict zones"
            ]
        elif risk_level == "MEDIUM":
            recommendations = [
                "Obtain a detailed survey from a licensed surveyor",
                "Apply for necessary clearances from the relevant authority",
                "Check with the local Tahsildar office for updated land records",
                "Consider getting an Environmental Impact Assessment (EIA) if near eco-sensitive zones"
            ]
        else:
            recommendations = [
                "Proceed with standard building plan approval from local authority",
                "Verify land title and encumbrance certificate",
                "Check for any pending litigation on the property",
                "Obtain necessary NOCs from relevant departments"
            ]

        return {
            "summary": explanations[0],
            "detailed_explanations": explanations,
            "recommendations": recommendations,
            "disclaimer": (
                "This report is for academic and preliminary assessment purposes only. "
                "Please verify with official government records before making any decisions."
            )
        }
