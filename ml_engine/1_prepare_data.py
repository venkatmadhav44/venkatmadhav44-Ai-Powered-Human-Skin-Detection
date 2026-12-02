"""
Data preparation, anti-leakage splitting, and skin image preprocessing for DermaLens AI.
"""

from __future__ import annotations

import json
import os
import zipfile
from pathlib import Path
from typing import Optional

import cv2
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def get_workspace_root() -> Path:
    """Return the project workspace root (parent of ml_engine/)."""
    return Path(__file__).resolve().parent.parent


def locate_or_extract_dataset(workspace_root: Optional[Path] = None) -> Path:
    """
    Dynamically locate SkinDisNet_2 in the workspace root or immediate subdirectories.
    If only SkinDisNet_2.zip exists and has not been extracted yet, extract it into
    ./data/SkinDisNet_2/ using Python's zipfile module.
    """
    root = workspace_root or get_workspace_root()

    candidate_dirs = [
        root / "SkinDisNet_2",
        root / "data" / "SkinDisNet_2",
    ]
    for sub in root.iterdir():
        if sub.is_dir() and sub.name not in {"ml_engine", ".git", "__pycache__"}:
            candidate_dirs.append(sub / "SkinDisNet_2")

    for candidate in candidate_dirs:
        if candidate.is_dir():
            if (candidate / "Preprocessed").is_dir():
                return candidate.resolve()
            nested = candidate / "SkinDisNet_2"
            if nested.is_dir() and (nested / "Preprocessed").is_dir():
                return nested.resolve()

    # If not extracted yet, look for SkinDisNet_2.zip
    zip_candidates = [root / "SkinDisNet_2.zip"]
    for sub in root.iterdir():
        if sub.is_dir():
            zip_candidates.append(sub / "SkinDisNet_2.zip")

    for zip_path in zip_candidates:
        if zip_path.is_file():
            extract_target = root / "data" / "SkinDisNet_2"
            extract_target.mkdir(parents=True, exist_ok=True)
            print(f"[Dataset] Extracting {zip_path} -> {extract_target} ...")
            with zipfile.ZipFile(zip_path, "r") as zf:
                zf.extractall(extract_target)

            if (extract_target / "Preprocessed").is_dir():
                return extract_target.resolve()
            nested = extract_target / "SkinDisNet_2"
            if nested.is_dir() and (nested / "Preprocessed").is_dir():
                return nested.resolve()
            return extract_target.resolve()

    raise FileNotFoundError(
        f"Could not find SkinDisNet_2 folder or SkinDisNet_2.zip in {root}"
    )


def dullrazor_hair_removal(image_bgr: np.ndarray) -> np.ndarray:
    """
    Remove hair/dark linear artifacts using DullRazor-style morphological black-hat
    filtering followed by Telea inpainting.
    """
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (17, 17))
    blackhat = cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, kernel)
    _, hair_mask = cv2.threshold(blackhat, 10, 255, cv2.THRESH_BINARY)
    # Dilate mask slightly to cover hair edges cleanly
    dilate_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    hair_mask = cv2.dilate(hair_mask, dilate_kernel, iterations=1)
    return cv2.inpaint(image_bgr, hair_mask, inpaintRadius=1, flags=cv2.INPAINT_TELEA)


def shades_of_gray_constancy(image_bgr: np.ndarray, power: float = 6.0) -> np.ndarray:
    """
    Apply Shades-of-Gray color constancy (Minkowski norm, p=6) to reduce
    smartphone flash and ambient lighting color bias.
    """
    img = image_bgr.astype(np.float32) + 1e-6
    channel_means = np.power(np.mean(np.power(img, power), axis=(0, 1)), 1.0 / power)
    norm_factor = np.sqrt(np.sum(np.square(channel_means))) / np.sqrt(3.0)
    scale = norm_factor / np.maximum(channel_means, 1e-6)
    balanced = np.clip(img * scale, 0.0, 255.0)
    return balanced.astype(np.uint8)


def clean_skin_image_uint8(image: np.ndarray) -> np.ndarray:
    """
    Run DullRazor hair removal, Shades-of-Gray color constancy, and resize to 224x224 RGB uint8.
    """
    if image is None or image.size == 0:
        raise ValueError("Input image is empty or None.")
    cleaned = dullrazor_hair_removal(image)
    cleaned = shades_of_gray_constancy(cleaned, power=6.0)
    resized = cv2.resize(cleaned, (224, 224), interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)


def clean_skin_image(image: np.ndarray) -> np.ndarray:
    """
    Full preprocessing pipeline:
      1. DullRazor-style morphological black-hat hair/artifact removal.
      2. Shades-of-Gray color constancy normalization.
      3. Resize to 224x224 RGB and apply ImageNet normalization.
    Returns float32 array of shape (224, 224, 3) in RGB order.
    """
    rgb_uint8 = clean_skin_image_uint8(image)
    rgb_float = rgb_uint8.astype(np.float32) / 255.0
    return (rgb_float - IMAGENET_MEAN) / IMAGENET_STD


def _inspect_dataset_structure(dataset_dir: Path) -> Optional[pd.DataFrame]:
    """Print detected folder structure and inspect any CSV metadata files."""
    print(f"[Dataset] Located SkinDisNet_2 at: {dataset_dir}")
    top_entries = sorted(p.name for p in dataset_dir.iterdir())
    print(f"[Dataset] Top-level entries: {top_entries}")

    preprocessed_dir = dataset_dir / "Preprocessed"
    if preprocessed_dir.is_dir():
        class_dirs = sorted(p.name for p in preprocessed_dir.iterdir() if p.is_dir())
        print(f"[Dataset] Preprocessed class folders ({len(class_dirs)}): {class_dirs}")

    csv_files = sorted(dataset_dir.glob("*.csv"))
    metadata_df = None
    for csv_path in csv_files:
        df = pd.read_csv(csv_path)
        print(f"[Metadata] Found CSV: {csv_path.name} | shape={df.shape}")
        print(f"[Metadata] Columns: {list(df.columns)}")
        if metadata_df is None:
            metadata_df = df
    return metadata_df


def _build_preprocessed_records(
    dataset_dir: Path, metadata_df: Optional[pd.DataFrame]
) -> pd.DataFrame:
    """
    Scan ONLY Preprocessed/ (strictly excluding Augmented/) and join with CSV metadata
    when available to preserve Patient_id for anti-leakage grouped splitting.
    """
    preprocessed_dir = dataset_dir / "Preprocessed"
    if not preprocessed_dir.is_dir():
        raise FileNotFoundError(f"Expected Preprocessed directory at {preprocessed_dir}")

    meta_lookup: dict[tuple[str, str], dict] = {}
    patient_col = None
    if metadata_df is not None:
        cols_lower = {c.lower(): c for c in metadata_df.columns}
        patient_col = cols_lower.get("patient_id") or cols_lower.get("patientid")
        folder_col = cols_lower.get("folder_name")
        image_col = cols_lower.get("image_id")
        diag_col = cols_lower.get("diagnosis")

        if folder_col and image_col:
            for _, row in metadata_df.iterrows():
                key = (str(row[folder_col]).strip(), str(row[image_col]).strip())
                meta_lookup[key] = {
                    "patient_id": str(row[patient_col]).strip() if patient_col else "",
                    "diagnosis": str(row[diag_col]).strip() if diag_col else "",
                }

    records = []
    class_dirs = sorted([p for p in preprocessed_dir.iterdir() if p.is_dir()])
    for class_dir in class_dirs:
        folder_name = class_dir.name
        # Derive clean display label (e.g. "Atopic Dermatitis (AD)" -> "Atopic Dermatitis")
        clean_label = folder_name.split(" (")[0].strip()
        for img_path in sorted(class_dir.iterdir()):
            if img_path.suffix.lower() not in IMAGE_EXTENSIONS:
                continue
            # Double-check anti-leakage guard: never include Augmented
            if "augmented" in [part.lower() for part in img_path.parts]:
                continue

            meta = meta_lookup.get((folder_name, img_path.stem), {})
            label = meta.get("diagnosis") or clean_label
            patient_id = meta.get("patient_id") or img_path.stem
            records.append(
                {
                    "image_path": str(img_path.resolve()),
                    "folder_name": folder_name,
                    "label": label,
                    "patient_id": patient_id,
                }
            )

    df = pd.DataFrame(records)
    if df.empty:
        raise RuntimeError(f"No images found inside {preprocessed_dir}")

    class_names = sorted(df["label"].unique().tolist())
    label_to_idx = {name: idx for idx, name in enumerate(class_names)}
    df["class_idx"] = df["label"].map(label_to_idx)
    return df


def prepare_splits(artifacts_dir: Optional[Path] = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Prepare 80/20 stratified (and patient-grouped if Patient_id exists) train/val splits
    from Preprocessed images only, saving train_split.csv, val_split.csv, and class_names.json.
    """
    workspace_root = get_workspace_root()
    dataset_dir = locate_or_extract_dataset(workspace_root)
    metadata_df = _inspect_dataset_structure(dataset_dir)
    df = _build_preprocessed_records(dataset_dir, metadata_df)

    has_real_patients = df["patient_id"].nunique() < len(df)
    if has_real_patients:
        print(
            f"[Split] Using StratifiedGroupKFold (5 folds -> 80/20) grouped by patient_id "
            f"({df['patient_id'].nunique()} unique patients across {len(df)} images)."
        )
        splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
        splits = list(splitter.split(df, df["class_idx"], groups=df["patient_id"]))
        # Pick the fold whose validation size is closest to 20%
        best_train_idx, best_val_idx = min(
            splits, key=lambda s: abs(len(s[1]) / len(df) - 0.20)
        )
    else:
        print("[Split] Using StratifiedKFold (5 folds -> 80/20) stratified by class.")
        splitter = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        best_train_idx, best_val_idx = next(splitter.split(df, df["class_idx"]))

    train_df = df.iloc[best_train_idx].reset_index(drop=True)
    val_df = df.iloc[best_val_idx].reset_index(drop=True)

    # Strict anti-leakage assertions
    assert not any("augmented" in p.lower() for p in train_df["image_path"])
    assert not any("augmented" in p.lower() for p in val_df["image_path"])
    if has_real_patients:
        overlap = set(train_df["patient_id"]).intersection(set(val_df["patient_id"]))
        assert len(overlap) == 0, f"Patient leakage detected: {overlap}"
        print("[Verify] Zero patient overlap between train and validation sets.")

    missing_paths = [p for p in df["image_path"] if not os.path.isfile(p)]
    assert len(missing_paths) == 0, f"Missing image files: {missing_paths[:5]}"
    print(f"[Verify] All {len(df)} image paths verified on disk.")

    out_dir = artifacts_dir or (Path(__file__).resolve().parent / "artifacts")
    out_dir.mkdir(parents=True, exist_ok=True)

    train_csv = out_dir / "train_split.csv"
    val_csv = out_dir / "val_split.csv"
    class_names_path = out_dir / "class_names.json"

    train_df.to_csv(train_csv, index=False)
    val_df.to_csv(val_csv, index=False)

    class_names = sorted(df["label"].unique().tolist())
    with open(class_names_path, "w", encoding="utf-8") as f:
        json.dump(class_names, f, indent=2)

    print(f"\n[Summary] Total Preprocessed images: {len(df)}")
    print(f"[Summary] Train: {len(train_df)} ({len(train_df)/len(df):.1%}) -> {train_csv}")
    print(f"[Summary] Val:   {len(val_df)} ({len(val_df)/len(df):.1%}) -> {val_csv}")

    summary = pd.DataFrame(
        {
            "Train": train_df["label"].value_counts(),
            "Val": val_df["label"].value_counts(),
        }
    ).fillna(0).astype(int)
    summary["Total"] = summary["Train"] + summary["Val"]
    print("\n[Class Distribution]")
    print(summary.to_string())

    return train_df, val_df


if __name__ == "__main__":
    prepare_splits()
