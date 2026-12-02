"""
Single-image inference and Grad-CAM++ explainability for DermaLens AI.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pandas as pd
import timm
import torch
from pytorch_grad_cam import GradCAMPlusPlus
from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget

ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"


def _load_prepare_module():
    """Import 1_prepare_data.py dynamically (filename starts with a digit)."""
    prep_path = Path(__file__).resolve().parent / "1_prepare_data.py"
    spec = importlib.util.spec_from_file_location("prepare_data", prep_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_prep = _load_prepare_module()
clean_skin_image = _prep.clean_skin_image


def _load_model_and_classes(
    checkpoint_path: Path | None = None,
    class_names_path: Path | None = None,
) -> tuple[torch.nn.Module, list[str]]:
    """Load trained EfficientNet-B0 weights and class names on CPU in eval mode."""
    ckpt = checkpoint_path or (ARTIFACTS_DIR / "efficientnet_b0_skindisnet.pth")
    cls_path = class_names_path or (ARTIFACTS_DIR / "class_names.json")

    if not ckpt.is_file():
        raise FileNotFoundError(f"Model checkpoint not found: {ckpt}")
    if not cls_path.is_file():
        raise FileNotFoundError(f"Class names file not found: {cls_path}")

    with open(cls_path, "r", encoding="utf-8") as f:
        class_names = json.load(f)

    device = torch.device("cpu")
    model = timm.create_model("efficientnet_b0", pretrained=False, num_classes=len(class_names))
    state_dict = torch.load(ckpt, map_location=device, weights_only=True)
    model.load_state_dict(state_dict)
    model.to(device)
    model.eval()
    return model, class_names


def analyze_skin_image(
    image_path: str | Path,
    output_heatmap_path: str | Path,
    preloaded: tuple[torch.nn.Module, list[str]] | None = None,
) -> dict[str, Any]:
    """
    Run preprocessing, CPU inference, Top-3 predictions, and Grad-CAM++ overlay generation.

    Args:
        image_path: Path to the input skin lesion image.
        output_heatmap_path: Path where the blended Grad-CAM++ overlay image will be saved.
        preloaded: Optional (model, class_names) tuple preloaded at server startup.

    Returns:
        Structured dictionary with top prediction, Top-3 predictions with confidence
        percentages, low_confidence_warning flag (< 0.60), and saved heatmap path.
    """
    img_path = Path(image_path)
    out_path = Path(output_heatmap_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    image_bgr = cv2.imread(str(img_path))
    if image_bgr is None:
        raise FileNotFoundError(f"Could not read image at: {img_path}")

    model, class_names = preloaded if preloaded is not None else _load_model_and_classes()

    # Preprocess image (DullRazor + Shades-of-Gray + 224x224 + ImageNet norm)
    cleaned_norm = clean_skin_image(image_bgr)
    input_tensor = (
        torch.from_numpy(cleaned_norm.transpose(2, 0, 1))
        .unsqueeze(0)
        .float()
    )

    with torch.no_grad():
        logits = model(input_tensor)
        probs = torch.softmax(logits, dim=1).squeeze(0).numpy()

    top_indices = np.argsort(probs)[::-1][:3]
    top_idx = int(top_indices[0])
    top_prob = float(probs[top_idx])

    top_3_predictions = [
        {
            "disease": class_names[int(idx)],
            "confidence": round(float(probs[int(idx)]), 4),
            "confidence_percent": round(float(probs[int(idx)]) * 100.0, 2),
        }
        for idx in top_indices
    ]

    # Grad-CAM++ targeting EfficientNet-B0's final convolutional layer (conv_head)
    target_layers = [model.conv_head]
    with GradCAMPlusPlus(model=model, target_layers=target_layers) as cam:
        grayscale_cam = cam(
            input_tensor=input_tensor,
            targets=[ClassifierOutputTarget(top_idx)],
        )[0]

    heatmap_uint8 = np.uint8(np.clip(grayscale_cam, 0.0, 1.0) * 255)
    heatmap_bgr = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)
    orig_resized_bgr = cv2.resize(image_bgr, (224, 224), interpolation=cv2.INTER_AREA)

    # Blend 0.45 JET colormap + 0.55 original image
    overlay_bgr = cv2.addWeighted(heatmap_bgr, 0.45, orig_resized_bgr, 0.55, 0.0)
    cv2.imwrite(str(out_path), overlay_bgr)

    return {
        "image_path": str(img_path.resolve()),
        "predicted_disease": class_names[top_idx],
        "top_confidence": round(top_prob, 4),
        "top_confidence_percent": round(top_prob * 100.0, 2),
        "low_confidence_warning": bool(top_prob < 0.60),
        "top_3_predictions": top_3_predictions,
        "heatmap_path": str(out_path.resolve()),
    }


if __name__ == "__main__":
    val_csv = ARTIFACTS_DIR / "val_split.csv"
    if not val_csv.is_file():
        raise FileNotFoundError(f"Validation split not found: {val_csv}")

    val_df = pd.read_csv(val_csv)
    sample_row = val_df.iloc[0]
    sample_image_path = sample_row["image_path"]
    true_label = sample_row["label"]
    heatmap_out = ARTIFACTS_DIR / "sample_gradcam_plus_plus.jpg"

    result = analyze_skin_image(sample_image_path, heatmap_out)
    result["ground_truth_label"] = true_label

    print(json.dumps(result, indent=2))
    assert Path(result["heatmap_path"]).is_file(), "Heatmap image was not saved!"
    print(f"\n[CLI Test] Confirmed saved Grad-CAM++ overlay at: {result['heatmap_path']}")
