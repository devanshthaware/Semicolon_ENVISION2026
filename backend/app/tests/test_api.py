from __future__ import annotations

import joblib
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.state import app_state
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health_and_metadata(client: TestClient) -> None:
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["ready"] is True
    assert body["artifacts"]["panel_loaded"] is True
    assert body["artifacts"]["risk_model_loaded"] is True
    assert body["artifacts"]["severity_model_loaded"] is True

    m = client.get("/api/v1/metadata")
    assert m.status_code == 200
    meta = m.json()
    assert meta["project"] == "AeroGuard AI"
    assert meta["data"]["nasa_power_collected"] is False
    assert meta["models"]["severity_classifier"]["release_status"] == "review_required"
    assert meta["models"]["severity_classifier"]["operational_endpoint_enabled"] is False


def test_dashboard_summary(client: TestClient) -> None:
    r = client.get("/api/v1/dashboard/summary")
    assert r.status_code == 200
    data = r.json()
    assert data["reported_incident_records"] == 363315
    assert data["airports_in_panel"] == 2817
    assert data["panel_rows"] == 1250748
    assert len(data["top_airports"]) > 0
    assert len(data["annual_trend"]) > 0


def test_airports_directory_and_detail(client: TestClient) -> None:
    r = client.get("/api/v1/airports?search=KDEN&limit=10&offset=0")
    assert r.status_code == 200
    data = r.json()
    assert data["total"] >= 1
    assert any(item["airport_id"] == "KDEN" for item in data["items"])

    d = client.get("/api/v1/airports/KDEN")
    assert d.status_code == 200
    detail = d.json()
    assert detail["airport"]["airport_id"] == "KDEN"
    assert detail["airport"]["coordinate_matched"] is True

    h = client.get("/api/v1/airports/KDEN/history?from=2025-01&to=2025-12")
    assert h.status_code == 200
    hist = h.json()
    assert hist["total_points"] == 12

    nf = client.get("/api/v1/airports/DOES_NOT_EXIST_999")
    assert nf.status_code == 404
    assert nf.json()["error"]["code"] == "AIRPORT_NOT_FOUND"

    bad_m = client.get("/api/v1/airports/KDEN/history?from=2025-13")
    assert bad_m.status_code == 422


def test_risk_prediction_parity_with_saved_pipeline(client: TestClient) -> None:
    airport_id = "KDEN"
    as_of_month = "2025-07"

    r = client.get(f"/api/v1/airports/{airport_id}/risk?as_of_month={as_of_month}")
    assert r.status_code == 200
    pred_json = r.json()
    assert pred_json["airport_id"] == airport_id
    assert pred_json["as_of_month"] == as_of_month
    assert pred_json["target_month"] == "2025-08"

    # Direct comparison against the original joblib bundle
    bundle = joblib.load(settings.risk_model_path)
    feature_cols = list(bundle["feature_columns"])
    row_df = app_state.data_service.get_panel_row(airport_id, as_of_month)
    assert len(row_df) == 1

    X = row_df[feature_cols]
    direct_pred = str(bundle["pipeline"].predict(X)[0])
    assert pred_json["risk_category"] == direct_pred

    direct_probs = bundle["pipeline"].predict_proba(X)[0]
    classes = [str(c) for c in bundle["pipeline"].classes_]
    for cls, p in zip(classes, direct_probs):
        assert abs(pred_json["class_scores"][cls] - round(float(p), 6)) < 1e-6


def test_risk_prediction_error_cases(client: TestClient) -> None:
    r_bad_month = client.get("/api/v1/airports/KDEN/risk?as_of_month=2025-99")
    assert r_bad_month.status_code == 422

    r_unknown = client.get("/api/v1/airports/UNKNOWN_XYZ/risk?as_of_month=2025-07")
    assert r_unknown.status_code == 404

    r_missing_row = client.get("/api/v1/airports/KDEN/risk?as_of_month=1980-01")
    assert r_missing_row.status_code == 422
    assert r_missing_row.json()["error"]["code"] == "FEATURES_UNAVAILABLE"


def test_forecast_and_hotspots(client: TestClient) -> None:
    f = client.get("/api/v1/analytics/forecast")
    assert f.status_code == 200
    fdata = f.json()
    assert fdata["available"] is True
    assert fdata["scope"] == "system_wide"
    assert fdata["horizon_months"] == 12

    f_scope = client.get("/api/v1/analytics/forecast?airport_id=KDEN")
    assert f_scope.status_code == 422
    assert f_scope.json()["error"]["code"] == "FORECAST_SCOPE_MISMATCH"

    hs = client.get("/api/v1/analytics/hotspots")
    assert hs.status_code == 200
    hsdata = hs.json()
    assert hsdata["available"] is True
    assert hsdata["eps_km"] == 25.0
    assert hsdata["min_samples"] == 8
    assert hsdata["total_clusters_excluding_noise"] == 718
    assert len(hsdata["clusters"]) == 718


def test_models_overview_shap_and_severity_gate(client: TestClient) -> None:
    ov = client.get("/api/v1/models/overview")
    assert ov.status_code == 200
    ovdata = ov.json()
    assert ovdata["risk_classifier"]["available"] is True
    assert ovdata["severity_classifier"]["release_status"] == "review_required"
    assert ovdata["severity_classifier"]["operational_endpoint_enabled"] is False

    # SHAP CSV generated by Notebook 08
    shap_resp = client.get("/api/v1/models/risk/explanations/global")
    assert shap_resp.status_code == 200
    shap_data = shap_resp.json()
    assert shap_data["available"] is True
    assert len(shap_data["features"]) == 15
    assert shap_data["features"][0]["feature"] == "numeric__ROLLING_12M_MEAN_PRIOR"

    # Severity operational endpoint must be gated
    sev_resp = client.post("/api/v1/models/damage-indication/predict", json={})
    assert sev_resp.status_code == 403
    assert sev_resp.json()["error"]["code"] == "SEVERITY_RELEASE_GATE_ACTIVE"


def test_airport_live_weather_endpoint(client: TestClient) -> None:
    w_zzzz = client.get("/api/v1/airports/ZZZZ/weather")
    assert w_zzzz.status_code == 200
    assert w_zzzz.json()["available"] is False

    w_404 = client.get("/api/v1/airports/DOES_NOT_EXIST_999/weather")
    assert w_404.status_code == 404

    w_kden = client.get("/api/v1/airports/KDEN/weather")
    assert w_kden.status_code == 200
    body = w_kden.json()
    assert body["airport_id"] == "KDEN"
    assert "available" in body
    assert "source" in body


def test_airport_live_traffic_and_sync_status(client: TestClient) -> None:
    t_zzzz = client.get("/api/v1/airports/ZZZZ/traffic")
    assert t_zzzz.status_code == 200
    assert t_zzzz.json()["available"] is False

    t_kden = client.get("/api/v1/airports/KDEN/traffic")
    assert t_kden.status_code == 200
    assert t_kden.json()["airport_id"] == "KDEN"
    assert "available" in t_kden.json()

    sync_resp = client.get("/api/v1/sync/status")
    assert sync_resp.status_code == 200
    sync_data = sync_resp.json()
    assert "sources" in sync_data
    assert "faa_wildlife_strikes" in sync_data["sources"]


def test_realtime_hubs_sse_and_sensors(client: TestClient) -> None:
    hubs_resp = client.get("/api/v1/live/hubs")
    assert hubs_resp.status_code == 200
    hubs_data = hubs_resp.json()
    assert len(hubs_data["hubs"]) == 5
    assert hubs_data["data_version"] >= 1

    # Sensor ingestion validates airport and payload
    bad_sensor = client.post(
        "/api/v1/sensors/UNKNOWN_999/detections",
        json={"sensor_type": "avian_radar", "sensor_id": "RADAR-01"},
    )
    assert bad_sensor.status_code == 404

    with client.stream("GET", "/api/v1/stream/events") as stream:
        assert stream.status_code == 200
        first_chunk = ""
        for line in stream.iter_lines():
            first_chunk += line + "\n"
            if "data_version" in line:
                break
        assert "event: connected" in first_chunk
