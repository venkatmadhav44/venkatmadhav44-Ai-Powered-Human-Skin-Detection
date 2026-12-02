# DermaLens AI

**DermaLens AI** is a full-stack, CPU-optimized skin disease decision-support application combining an **EfficientNet-B0** image classifier with **Grad-CAM++** visual explainability, a **FastAPI + SQLite** backend with a **Chronotherapeutic Cure & Medication Timing Engine**, and a **React + Vite + Tailwind CSS** patient dashboard.

> **Medical Disclaimer:** DermaLens AI provides educational decision-support only and is **not** a substitute for an in-person evaluation by a licensed dermatologist or physician.

---

## Project Structure

```text
skin disease/
├── SkinDisNet_2/                  # Local dataset (Preprocessed/, Augmented/, SkinDisNet_Metadata.csv)
├── ml_engine/                     # Part 1: Data prep, CPU training, & Grad-CAM++ inference
│   ├── requirements.txt
│   ├── 1_prepare_data.py
│   ├── 2_train_model.py
│   ├── 3_predict_and_heatmap.py
│   └── artifacts/                 # train_split.csv, val_split.csv, class_names.json, .pth, confusion_matrix.png
├── backend/                       # Part 2: FastAPI, SQLite, PyJWT auth, & Cure Engine
│   ├── requirements.txt
│   ├── test_api.py
│   ├── storage/                   # Uploaded lesion images & generated Grad-CAM++ heatmaps
│   └── app/
│       ├── main.py
│       ├── config.py
│       ├── database.py
│       ├── models.py
│       ├── schemas.py
│       ├── auth.py
│       ├── cure_engine.py
│       ├── ml_service.py
│       └── routes_scan.py
├── frontend/                      # Part 3: React + Vite + Tailwind CSS v4 dashboard
│   ├── package.json
│   ├── vite.config.js
│   ├── index.html
│   └── src/
│       ├── index.css
│       ├── main.jsx
│       ├── App.jsx
│       ├── api/client.js
│       └── components/
│           ├── AuthView.jsx
│           ├── ScanUploader.jsx
│           ├── DiagnosisResult.jsx
│           └── ScanHistory.jsx
├── run_dermalens.bat              # Windows one-click launcher (Backend + Frontend)
└── run_dermalens.sh               # macOS/Linux launcher (Backend + Frontend)
```

---

## Supported Conditions (6 Classes)

Trained exclusively on the **1,710 original `Preprocessed`** images from `SkinDisNet_2` (with `Augmented/` excluded and `StratifiedGroupKFold` grouped by `Patient_id` across 416 unique patients to prevent data leakage):

1. **Atopic Dermatitis**
2. **Contact Dermatitis**
3. **Eczema**
4. **Scabies**
5. **Seborrheic Dermatitis**
6. **Tinea Corporis**

---

## Quick Start

### 1. One-Command Launch (After Setup)
- **Windows:** Double-click `run_dermalens.bat` (or run `.\run_dermalens.bat`)
- **macOS / Linux:**
  ```bash
  chmod +x run_dermalens.sh
  ./run_dermalens.sh
  ```
- **Frontend:** `http://localhost:5173`
- **Backend Swagger Docs:** `http://localhost:8000/docs`

---

### 2. Manual Setup & Step-by-Step Execution

#### Part 1 — ML Engine (`ml_engine/`)
```bash
pip install -r ml_engine/requirements.txt

# 1. Prepare anti-leakage 80/20 patient-grouped splits & verify image paths
python ml_engine/1_prepare_data.py

# 2. Train EfficientNet-B0 on CPU (Phase 1: 3 epochs head, Phase 2: 7 epochs top-2 blocks)
python ml_engine/2_train_model.py

# 3. Test single-image inference & Grad-CAM++ overlay generation
python ml_engine/3_predict_and_heatmap.py
```

#### Part 2 — FastAPI Backend (`backend/`)
```bash
pip install -r backend/requirements.txt

# Run automated end-to-end API verification (auth, upload, Grad-CAM++, cure schedule)
python backend/test_api.py

# Start the API server
cd backend
uvicorn app.main:app --reload --port 8000
```

#### Part 3 — React Frontend (`frontend/`)
```bash
cd frontend
npm install
npm run dev
```

To create a production build:
```bash
cd frontend
npm run build
```

---

## Key Features

- **Anti-Leakage Preprocessing:** DullRazor-style morphological black-hat hair removal, Shades-of-Gray (`p=6`) color constancy normalization, and `224x224` ImageNet normalization.
- **CPU-Optimized Inference & Explainability:** Preloads `efficientnet_b0_skindisnet.pth` once via FastAPI `lifespan` and generates **Grad-CAM++** overlays targeting `conv_head`.
- **Symptom-Aware Refinement & Chronotherapeutic Schedule:** Adjusts candidate probabilities using patient symptom metadata (`itch_level`, `night_itching`, `ring_shaped_border`, `duration_days`, `body_location`) and outputs a **Morning → Afternoon → Night** care timeline, active ingredients, precautions, and red-flag escalation warnings.
- **Interactive Patient Dashboard:** Split-slider, side-by-side, and opacity-overlay Grad-CAM++ inspection, printable doctor report (`window.print()`), and scan history with side-by-side healing progress comparison.
