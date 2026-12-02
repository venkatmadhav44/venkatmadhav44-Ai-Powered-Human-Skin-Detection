"""
CPU-optimized EfficientNet-B0 training and evaluation pipeline for DermaLens AI.
"""

from __future__ import annotations

import importlib.util
import json
import time
from pathlib import Path

import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import timm
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import classification_report, confusion_matrix, ConfusionMatrixDisplay
from sklearn.utils.class_weight import compute_class_weight
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms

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
clean_skin_image_uint8 = _prep.clean_skin_image_uint8
IMAGENET_MEAN = _prep.IMAGENET_MEAN.tolist()
IMAGENET_STD = _prep.IMAGENET_STD.tolist()


class SkinDiseaseDataset(Dataset):
    """Dataset that applies DullRazor + Shades-of-Gray cleaning and optional train augmentations."""

    def __init__(self, df: pd.DataFrame, is_train: bool = False):
        self.paths = df["image_path"].tolist()
        self.labels = df["class_idx"].tolist()
        self.is_train = is_train

        # Pre-clean images into memory (~257 MB for 1,710 x 224x224x3 uint8) to speed up CPU epochs
        self.cleaned_images: list[np.ndarray] = []
        for path in self.paths:
            img_bgr = cv2.imread(path)
            if img_bgr is None:
                raise FileNotFoundError(f"Failed to read image: {path}")
            if self.is_train:
                self.cleaned_images.append(clean_skin_image_uint8(img_bgr))
            else:
                self.cleaned_images.append(clean_skin_image(img_bgr))

        self.train_transform = transforms.Compose(
            [
                transforms.RandomHorizontalFlip(p=0.5),
                transforms.RandomVerticalFlip(p=0.5),
                transforms.RandomRotation(degrees=15),
                transforms.ColorJitter(brightness=0.15, contrast=0.15),
                transforms.ToTensor(),
                transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
            ]
        )

    def __len__(self) -> int:
        return len(self.labels)

    def __getitem__(self, idx: int):
        img = self.cleaned_images[idx]
        if self.is_train:
            tensor = self.train_transform(Image.fromarray(img))
        else:
            tensor = torch.from_numpy(img.transpose(2, 0, 1)).float()
        return tensor, torch.tensor(self.labels[idx], dtype=torch.long)


def set_seed(seed: int = 42) -> None:
    np.random.seed(seed)
    torch.manual_seed(seed)


def run_epoch(
    model: nn.Module,
    loader: DataLoader,
    criterion: nn.Module,
    device: torch.device,
    optimizer: torch.optim.Optimizer | None = None,
) -> tuple[float, float, list[int], list[int]]:
    """Run one training or evaluation epoch and return (loss, accuracy, preds, targets)."""
    is_train = optimizer is not None
    model.train() if is_train else model.eval()

    total_loss = 0.0
    correct = 0
    total = 0
    all_preds: list[int] = []
    all_targets: list[int] = []

    with torch.set_grad_enabled(is_train):
        for inputs, targets in loader:
            inputs = inputs.to(device)
            targets = targets.to(device)

            if is_train:
                optimizer.zero_grad()

            outputs = model(inputs)
            loss = criterion(outputs, targets)

            if is_train:
                loss.backward()
                optimizer.step()

            total_loss += loss.item() * inputs.size(0)
            preds = outputs.argmax(dim=1)
            correct += (preds == targets).sum().item()
            total += targets.size(0)
            all_preds.extend(preds.cpu().tolist())
            all_targets.extend(targets.cpu().tolist())

    return total_loss / total, correct / total, all_preds, all_targets


def save_confusion_matrix(
    targets: list[int], preds: list[int], class_names: list[str], out_path: Path
) -> None:
    """Plot and save validation confusion matrix."""
    cm = confusion_matrix(targets, preds)
    fig, ax = plt.subplots(figsize=(9, 7))
    disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=class_names)
    disp.plot(ax=ax, cmap="Blues", xticks_rotation=30, values_format="d")
    ax.set_title("DermaLens AI - EfficientNet-B0 Validation Confusion Matrix")
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close(fig)


def train() -> None:
    set_seed(42)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[Train] Using device: {device}")

    train_csv = ARTIFACTS_DIR / "train_split.csv"
    val_csv = ARTIFACTS_DIR / "val_split.csv"
    class_names_path = ARTIFACTS_DIR / "class_names.json"

    if not train_csv.is_file() or not val_csv.is_file():
        raise FileNotFoundError(
            "train_split.csv / val_split.csv not found. Run 1_prepare_data.py first."
        )

    train_df = pd.read_csv(train_csv)
    val_df = pd.read_csv(val_csv)

    with open(class_names_path, "r", encoding="utf-8") as f:
        class_names = json.load(f)
    num_classes = len(class_names)
    print(f"[Train] Classes ({num_classes}): {class_names}")

    print("[Train] Preprocessing and caching dataset in memory...")
    t0 = time.time()
    train_dataset = SkinDiseaseDataset(train_df, is_train=True)
    val_dataset = SkinDiseaseDataset(val_df, is_train=False)
    print(f"[Train] Dataset ready in {time.time() - t0:.1f}s")

    train_loader = DataLoader(train_dataset, batch_size=16, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_dataset, batch_size=16, shuffle=False, num_workers=0)

    # Class-weighted CrossEntropyLoss for imbalance
    class_weights = compute_class_weight(
        class_weight="balanced",
        classes=np.arange(num_classes),
        y=train_df["class_idx"].to_numpy(),
    )
    weight_tensor = torch.tensor(class_weights, dtype=torch.float32, device=device)
    criterion = nn.CrossEntropyLoss(weight=weight_tensor)

    model = timm.create_model("efficientnet_b0", pretrained=True, num_classes=num_classes)
    model = model.to(device)

    best_val_acc = 0.0
    best_preds: list[int] = []
    best_targets: list[int] = []
    checkpoint_path = ARTIFACTS_DIR / "efficientnet_b0_skindisnet.pth"

    # ---------------- Phase 1: Frozen backbone (3 epochs) ----------------
    print("\n[Phase 1] Freezing backbone; training classifier head for 3 epochs...")
    for param in model.parameters():
        param.requires_grad = False
    for param in model.classifier.parameters():
        param.requires_grad = True

    optimizer_p1 = torch.optim.AdamW(
        filter(lambda p: p.requires_grad, model.parameters()), lr=1e-3, weight_decay=1e-4
    )
    scheduler_p1 = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer_p1, T_max=3)

    for epoch in range(1, 4):
        t_ep = time.time()
        tr_loss, tr_acc, _, _ = run_epoch(model, train_loader, criterion, device, optimizer_p1)
        val_loss, val_acc, val_preds, val_targets = run_epoch(model, val_loader, criterion, device)
        scheduler_p1.step()

        print(
            f"  Epoch {epoch}/3 | Train Loss: {tr_loss:.4f} Acc: {tr_acc:.4f} | "
            f"Val Loss: {val_loss:.4f} Acc: {val_acc:.4f} ({time.time() - t_ep:.1f}s)"
        )
        if val_acc > best_val_acc:
            best_val_acc = val_acc
            best_preds, best_targets = val_preds, val_targets
            torch.save(model.state_dict(), checkpoint_path)

    # ---------------- Phase 2: Unfreeze top 2 blocks (7 epochs) ----------------
    print("\n[Phase 2] Unfreezing top 2 blocks + conv_head; fine-tuning for 7 epochs...")
    for block in model.blocks[-2:]:
        for param in block.parameters():
            param.requires_grad = True
    for param in model.conv_head.parameters():
        param.requires_grad = True
    for param in model.bn2.parameters():
        param.requires_grad = True

    optimizer_p2 = torch.optim.AdamW(
        filter(lambda p: p.requires_grad, model.parameters()), lr=3e-4, weight_decay=1e-4
    )
    scheduler_p2 = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer_p2, T_max=7)

    for epoch in range(1, 8):
        t_ep = time.time()
        tr_loss, tr_acc, _, _ = run_epoch(model, train_loader, criterion, device, optimizer_p2)
        val_loss, val_acc, val_preds, val_targets = run_epoch(model, val_loader, criterion, device)
        scheduler_p2.step()

        print(
            f"  Epoch {epoch}/7 | Train Loss: {tr_loss:.4f} Acc: {tr_acc:.4f} | "
            f"Val Loss: {val_loss:.4f} Acc: {val_acc:.4f} ({time.time() - t_ep:.1f}s)"
        )
        if val_acc > best_val_acc:
            best_val_acc = val_acc
            best_preds, best_targets = val_preds, val_targets
            torch.save(model.state_dict(), checkpoint_path)

    print(f"\n[Done] Best Validation Accuracy: {best_val_acc:.4f}")
    print(f"[Done] Saved best checkpoint -> {checkpoint_path}")

    cm_path = ARTIFACTS_DIR / "confusion_matrix.png"
    save_confusion_matrix(best_targets, best_preds, class_names, cm_path)
    print(f"[Done] Saved confusion matrix -> {cm_path}")

    print("\n[Validation Classification Report (Best Checkpoint)]")
    print(classification_report(best_targets, best_preds, target_names=class_names, digits=4))


if __name__ == "__main__":
    train()
