"""Bridge between FastAPI lifespan and ml_engine/3_predict_and_heatmap.py."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any

from app.config import settings


def _load_predict_module():
    predict_path = settings.ML_ENGINE_DIR / "3_predict_and_heatmap.py"
    if not predict_path.is_file():
        raise FileNotFoundError(f"ML inference module not found at: {predict_path}")
    spec = importlib.util.spec_from_file_location("predict_and_heatmap", predict_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_predict_mod = _load_predict_module()


def preload_model_bundle() -> tuple[Any, list[str]]:
    """Load EfficientNet-B0 checkpoint and class names once at FastAPI startup."""
    return _predict_mod._load_model_and_classes()


def run_skin_analysis(
    image_path: Path,
    heatmap_path: Path,
    preloaded_bundle: tuple[Any, list[str]] | None = None,
) -> dict[str, Any]:
    """Run clean_skin_image + EfficientNet-B0 inference + Grad-CAM++ overlay."""
    return _predict_mod.analyze_skin_image(
        image_path=image_path,
        output_heatmap_path=heatmap_path,
        preloaded=preloaded_bundle,
    )
