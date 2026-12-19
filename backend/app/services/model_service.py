from __future__ import annotations

import json
import logging
from typing import Any, Optional

import joblib
import numpy as np
import pandas as pd
import sklearn

from app.core.config import Settings, settings

logger = logging.getLogger("aeroguard.models")

EXPECTED_RISK_KEYS = {
    "pipeline",
    "model_name",
    "feature_columns",
    "target_column",
    "target_definition",
    "risk_threshold_positive_median",
    "risk_label_rules",
    "train_end_exclusive",
    "test_start",
    "limitations",
}

EXPECTED_SEVERITY_KEYS = {
    "pipeline",
    "feature_columns",
    "target",
    "target_classes",
    "balance_method",
    "training_class_weights",
}


class ModelService:
    """Loads, validates, and serves the trained joblib pipelines without retraining."""

    def __init__(self, cfg: Settings = settings) -> None:
        self.cfg = cfg
        self.risk_bundle: Optional[dict[str, Any]] = None
        self.severity_bundle: Optional[dict[str, Any]] = None
        self.risk_available: bool = False
        self.severity_available: bool = False
        self.risk_error: Optional[str] = None
        self.severity_error: Optional[str] = None
        self.risk_comparison: list[dict[str, Any]] = []
        self.risk_metadata_file: dict[str, Any] = {}
        self.severity_comparison: list[dict[str, Any]] = []
        self.shap_global: list[dict[str, Any]] = []
        self.shap_available: bool = False

    def load(self) -> None:
        self._load_reports()
        if self.cfg.load_risk_model:
            self._load_risk_bundle()
        else:
            self.risk_error = "Risk model loading disabled by configuration."
        if self.cfg.load_severity_model:
            self._load_severity_bundle()
        else:
            self.severity_error = "Severity model loading disabled by configuration."

    def _load_reports(self) -> None:
        risk_cmp_path = self.cfg.reports_dir / "risk_model_comparison.csv"
        if risk_cmp_path.exists():
            self.risk_comparison = pd.read_csv(risk_cmp_path).replace({np.nan: None}).to_dict(orient="records")

        risk_meta_path = self.cfg.reports_dir / "risk_model_metadata.json"
        if risk_meta_path.exists():
            self.risk_metadata_file = json.loads(risk_meta_path.read_text(encoding="utf-8"))

        sev_cmp_path = self.cfg.reports_dir / "severity_model_comparison.csv"
        if sev_cmp_path.exists():
            self.severity_comparison = pd.read_csv(sev_cmp_path).replace({np.nan: None}).to_dict(orient="records")

        shap_path = self.cfg.reports_dir / "shap_global_feature_importance.csv"
        if shap_path.exists():
            self.shap_global = pd.read_csv(shap_path).replace({np.nan: None}).to_dict(orient="records")
            self.shap_available = len(self.shap_global) > 0
        else:
            self.shap_available = False

    def _load_risk_bundle(self) -> None:
        path = self.cfg.risk_model_path
        if not path.exists():
            self.risk_error = f"Model file not found: {path.name}"
            logger.warning(self.risk_error)
            return
        try:
            bundle = joblib.load(path)
            if not isinstance(bundle, dict):
                raise ValueError("Risk bundle is not a dictionary.")
            missing_keys = EXPECTED_RISK_KEYS - set(bundle.keys())
            if missing_keys:
                raise ValueError(f"Risk bundle missing keys: {sorted(missing_keys)}")
            pipe = bundle["pipeline"]
            if not hasattr(pipe, "named_steps") or not {"preprocessor", "classifier"}.issubset(pipe.named_steps.keys()):
                raise ValueError("Risk pipeline does not contain expected steps ['preprocessor', 'classifier'].")
            self.risk_bundle = bundle
            self.risk_available = True
            logger.info("Loaded risk_classifier.joblib (%s, %d features)", bundle.get("model_name"), len(bundle.get("feature_columns", [])))
        except Exception as exc:
            self.risk_error = f"Failed to load risk bundle: {exc}"
            logger.error(self.risk_error)

    def _load_severity_bundle(self) -> None:
        path = self.cfg.severity_model_path
        if not path.exists():
            self.severity_error = f"Model file not found: {path.name}"
            logger.warning(self.severity_error)
            return
        try:
            bundle = joblib.load(path)
            if not isinstance(bundle, dict):
                raise ValueError("Severity bundle is not a dictionary.")
            missing_keys = EXPECTED_SEVERITY_KEYS - set(bundle.keys())
            if missing_keys:
                raise ValueError(f"Severity bundle missing keys: {sorted(missing_keys)}")
            pipe = bundle["pipeline"]
            if not hasattr(pipe, "named_steps") or not {"prep", "model"}.issubset(pipe.named_steps.keys()):
                raise ValueError("Severity pipeline does not contain expected steps ['prep', 'model'].")
            self.severity_bundle = bundle
            self.severity_available = True
            logger.info("Loaded severity_classifier.joblib (target=%s, %d features)", bundle.get("target"), len(bundle.get("feature_columns", [])))
        except Exception as exc:
            self.severity_error = f"Failed to load severity bundle: {exc}"
            logger.error(self.severity_error)

    def predict_risk(self, row_df: pd.DataFrame) -> dict[str, Any]:
        if not self.risk_available or self.risk_bundle is None:
            raise RuntimeError(self.risk_error or "Risk model is not available.")
        feature_cols = list(self.risk_bundle["feature_columns"])
        missing_cols = [c for c in feature_cols if c not in row_df.columns]
        if missing_cols:
            raise ValueError(f"Missing required feature columns: {missing_cols}")

        X = row_df[feature_cols].copy()
        pipe = self.risk_bundle["pipeline"]
        pred = str(pipe.predict(X)[0])

        class_scores: Optional[dict[str, float]] = None
        if hasattr(pipe, "predict_proba"):
            probs = pipe.predict_proba(X)[0]
            classes = [str(c) for c in pipe.classes_]
            class_scores = {cls: round(float(p), 6) for cls, p in zip(classes, probs)}

        feature_values = X.iloc[0].replace({np.nan: None}).to_dict()
        return {
            "risk_category": pred,
            "class_scores": class_scores,
            "model_name": str(self.risk_bundle.get("model_name", "Unknown")),
            "risk_threshold_positive_median": float(self.risk_bundle["risk_threshold_positive_median"])
            if self.risk_bundle.get("risk_threshold_positive_median") is not None
            else None,
            "risk_label_rules": dict(self.risk_bundle.get("risk_label_rules", {})),
            "feature_values_used": feature_values,
            "limitations": list(self.risk_bundle.get("limitations", [])),
        }

    def get_risk_info(self) -> dict[str, Any]:
        if self.risk_bundle is not None:
            classes = [str(c) for c in self.risk_bundle["pipeline"].classes_]
            return {
                "available": True,
                "model_name": self.risk_bundle.get("model_name"),
                "target_column": self.risk_bundle.get("target_column"),
                "target_definition": self.risk_bundle.get("target_definition"),
                "feature_columns": list(self.risk_bundle.get("feature_columns", [])),
                "feature_count": len(self.risk_bundle.get("feature_columns", [])),
                "classes": classes,
                "medium_class_note": (
                    "Only High and Low classes exist in the trained classifier because risk_threshold_positive_median is 1.0 (no integer count falls in 0 < count < 1.0)."
                    if "Medium" not in classes
                    else None
                ),
                "risk_threshold_positive_median": self.risk_bundle.get("risk_threshold_positive_median"),
                "risk_label_rules": self.risk_bundle.get("risk_label_rules", {}),
                "train_end_exclusive": str(self.risk_bundle.get("train_end_exclusive")),
                "test_start": str(self.risk_bundle.get("test_start")),
                "pipeline_steps": list(self.risk_bundle["pipeline"].named_steps.keys()),
                "comparison_metrics": self.risk_comparison,
                "limitations": self.risk_bundle.get("limitations", []),
                "sklearn_version": sklearn.__version__,
            }
        return {
            "available": False,
            "error": self.risk_error,
            "metadata_file": self.risk_metadata_file,
            "comparison_metrics": self.risk_comparison,
        }

    def get_severity_info(self) -> dict[str, Any]:
        base = {
            "available": self.severity_available,
            "release_status": "review_required",
            "operational_endpoint_enabled": False,
            "status_banner": "Research model - validation review required",
            "target": "INDICATED_DAMAGE",
            "target_description": "Binary damage-indication field in FAA strike reports (0 = No indicated damage [340,893 rows]; 1 = Indicated damage [22,422 rows]). Not a multi-class ICAO damage-severity classifier.",
            "comparison_metrics": self.severity_comparison,
            "leakage_audit_summary": "Notebook 07 initialized LEAKAGE_COLS = [] and retained 100 columns including post-event outcome/investigation fields (DAMAGE_LEVEL, DAM_*, STR_*, ING_*, COST_REPAIRS, AOS, EFFECT, NR_INJURIES, NR_FATALITIES, REMARKS, LUPDATE). Operational pre-event prediction is gated and disabled.",
        }
        if self.severity_bundle is not None:
            base.update(
                {
                    "target_classes": [str(c) for c in self.severity_bundle.get("target_classes", [])],
                    "balance_method": self.severity_bundle.get("balance_method"),
                    "training_class_weights": {
                        str(k): round(float(v), 4)
                        for k, v in self.severity_bundle.get("training_class_weights", {}).items()
                    },
                    "feature_count": len(self.severity_bundle.get("feature_columns", [])),
                    "pipeline_steps": list(self.severity_bundle["pipeline"].named_steps.keys()),
                }
            )
        else:
            base["error"] = self.severity_error
        return base

    def get_shap_info(self) -> dict[str, Any]:
        if self.shap_available:
            return {
                "available": True,
                "features": self.shap_global,
                "disclaimer": "SHAP values explain global model behaviour on sampled rows, not causal relationships.",
            }
        return {
            "available": False,
            "features": [],
            "reason": "Not generated in the latest notebook run (shap package was not installed when Notebook 08 executed).",
            "disclaimer": "SHAP values explain global model behaviour, not causal relationships.",
        }
