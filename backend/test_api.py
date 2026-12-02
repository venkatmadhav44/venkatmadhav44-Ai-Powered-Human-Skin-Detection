"""Automated end-to-end TestClient verification for DermaLens AI backend."""

from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.main import app


def run_test() -> None:
    val_csv = PROJECT_ROOT / "ml_engine" / "artifacts" / "val_split.csv"
    assert val_csv.is_file(), f"Missing {val_csv}"
    val_df = pd.read_csv(val_csv)
    sample_row = val_df.iloc[0]
    sample_image_path = Path(sample_row["image_path"])
    assert sample_image_path.is_file(), f"Missing sample image: {sample_image_path}"

    unique_suffix = uuid.uuid4().hex[:8]
    test_email = f"patient_{unique_suffix}@dermalens.ai"
    test_password = "StrongTestPassword123!"

    with TestClient(app) as client:
        # 1. Health check
        health = client.get("/health")
        assert health.status_code == 200, health.text

        # 2. Register user
        reg_resp = client.post(
            "/api/v1/auth/register",
            json={
                "email": test_email,
                "full_name": "Test Patient",
                "password": test_password,
            },
        )
        assert reg_resp.status_code == 201, reg_resp.text

        # 3. Login user
        login_resp = client.post(
            "/api/v1/auth/login",
            json={"email": test_email, "password": test_password},
        )
        assert login_resp.status_code == 200, login_resp.text
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 4. Analyze validation image with sample symptoms
        with open(sample_image_path, "rb") as img_f:
            analyze_resp = client.post(
                "/api/v1/scans/analyze",
                headers=headers,
                files={"file": (sample_image_path.name, img_f, "image/jpeg")},
                data={
                    "itch_level": "severe",
                    "night_itching": "false",
                    "ring_shaped_border": "false",
                    "duration_days": "10",
                    "body_location": "hand",
                },
            )
        assert analyze_resp.status_code == 200, analyze_resp.text
        scan_data = analyze_resp.json()

        # 5. Verify heatmap file created in backend/storage/heatmaps/
        heatmap_filename = Path(scan_data["heatmap_url"]).name
        heatmap_disk_path = settings.HEATMAP_DIR / heatmap_filename
        assert heatmap_disk_path.is_file(), f"Heatmap not found at {heatmap_disk_path}"

        # 6. Verify history & detail endpoints
        hist_resp = client.get("/api/v1/scans/history", headers=headers)
        assert hist_resp.status_code == 200, hist_resp.text
        assert len(hist_resp.json()) >= 1

        detail_resp = client.get(f"/api/v1/scans/{scan_data['id']}", headers=headers)
        assert detail_resp.status_code == 200, detail_resp.text

        # 7. Verify strict owner-only access (second user gets 403)
        other_reg = client.post(
            "/api/v1/auth/register",
            json={
                "email": f"other_{unique_suffix}@dermalens.ai",
                "full_name": "Other User",
                "password": test_password,
            },
        )
        assert other_reg.status_code == 201, other_reg.text
        other_headers = {"Authorization": f"Bearer {other_reg.json()['access_token']}"}
        forbidden_resp = client.get(f"/api/v1/scans/{scan_data['id']}", headers=other_headers)
        assert forbidden_resp.status_code == 403, forbidden_resp.text

        print(f"[PASS] Verified Grad-CAM++ heatmap saved at: {heatmap_disk_path}")
        print(f"[PASS] Ground truth label: {sample_row['label']}")
        print("[PASS] Analyze response & chronotherapeutic treatment schedule:")
        print(json.dumps(scan_data, indent=2))


if __name__ == "__main__":
    run_test()
