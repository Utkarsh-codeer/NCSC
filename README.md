# JALDRISHTI (जल-दृष्टि — "Water Vision")
### AI-Assisted Multiscale Satellite & Field Monitoring, Predictive Health Assessment, and Societal Action Dossier for Local Water Bodies

[![NCSC 2026-2027](https://img.shields.io/badge/NCSC-2026--2027-blue.svg)](https://n-csc.in/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python: 3.11](https://img.shields.io/badge/Python-3.11-brightgreen.svg)]()
[![100% Free & Open Source](https://img.shields.io/badge/FOSS-100%25-orange.svg)]()

> **National Children's Science Congress (NCSC) 2026–2027**  
> **Focal Theme**: Science and Innovation for Sustainability  
> **Primary Sub-Theme**: Sub-Theme 3 — Water: Harvesting, Harnessing, Recycling & Conservation  
> **Secondary Sub-Theme**: Sub-Theme 5 — Application of Indian Knowledge Systems for Sustainability  
> **Target Category**: Senior (14–17 Years / Class 9–11)

---

## 1. Executive Summary

Local water bodies across India (village ponds, tanks, baolis, johads, and tals) are disappearing at an alarming rate due to unrecorded siltation, illegal boundary encroachment, and severance of feeder channels. When communities or local panchayats seek restoration funding or judicial protection (*Hinch Lal Tiwari vs. Kamala Devi, 2001*), they lack **objective, continuous, long-term historical records**.

**JalDrishti** bridges this gap with a 100% free and open-source (₹0 cost) environmental intelligence system that:
1. **Reconstructs a 10-Year Satellite Time-Series (2016–2026)** using multi-spectral Copernicus Sentinel-2 (10m) and Landsat (30m) data.
2. **Implements a Dual-AI Multiscale Framework**:
   - *Macro-Scale*: Supervised Multi-Spectral Random Forest on GEE exploiting Shortwave-Infrared (B11) and Near-Infrared (B8) water physics.
   - *Micro-Scale*: High-resolution YOLOv8-Seg instance segmentation for micro-shoreline delineation and threat detection on aerial/drone imagery.
3. **Applies Non-Parametric Statistics**: Mann-Kendall monotonic trend tests, Sen's slope rate ($\text{m}^2/\text{year}$), and IMD gridded rainfall decoupling analysis.
4. **Integrates Empirical Ground-Truthing**: GPS perimeter walks projected to metric UTM grids with Shoelace polygon calculations.
5. **Preserves Indian Knowledge Systems (IKS)**: Structured elder oral history interviews to map historical catchments and community conservation traditions.
6. **Generates Civic Action Dossiers**: Automated restoration action plans submitted directly to local Gram Panchayats and Urban Local Bodies.

---

## 2. Repository Structure

```
NCSC/
├── README.md                            # Comprehensive project overview
├── LICENSE                              # Open-source MIT License
├── requirements.txt                     # 100% Free & Open-Source Python dependencies
├── config.yaml                          # Centralized site coordinates & algorithm thresholds
├── setup_env.sh                         # Automated environment setup script
│
├── docs/                                # Synchronized Documentation Suite
│   ├── PRD.md                           # Product Requirements Document (v2.0)
│   ├── TECHNICAL_SPECIFICATION.md       # Full mathematical & technical specification (v2.0)
│   ├── ARCHITECTURE.md                  # Modular system architecture & dataflow diagrams
│   ├── TRACEABILITY_MATRIX.md           # PRD Requirement -> Code -> Verification mapping
│   ├── MODEL_CARD.md                    # Formal model documentation (Random Forest & YOLO)
│   ├── NCSC_DEFENSIBILITY_AND_VIVA_GUIDE.md # Student defense preparation & jury Q&A
│   ├── DATA_DICTIONARY.md               # Input & processed data schemas
│   └── SOCIETAL_IMPACT_FRAMEWORK.md     # Panchayat action & replication framework
│
├── jaldrishti/                          # Core Python Package
│   ├── config.py                        # YAML configuration dataclass parser
│   ├── preprocessing/                   # Cloud masking & spectral index calculation (NDWI, MNDWI)
│   ├── models/                          # Baseline, Multi-Spectral RF, and YOLOv8-Seg evaluator
│   ├── statistics/                      # Mann-Kendall, Sen's slope, and rainfall correlation
│   ├── validation/                      # Ground-truth GPS comparison & multi-model benchmarking
│   ├── community_iks/                   # Qualitative elder interview coding engine
│   └── reporting/                       # Automated Civic Action Dossier generator
│
├── gee/                                 # Google Earth Engine JavaScript Modules
│   ├── 01_data_collection.js            # Sentinel-2 filtering & QA60 cloud masking
│   ├── 02_spectral_indices.js           # NDWI, MNDWI, AWEI_sh calculation
│   ├── 03_random_forest_classification.js # Supervised 50-tree Random Forest classifier
│   └── 04_export_timeseries.js          # Multi-year area extraction & CSV export
│
├── data/                                # Data Assets
│   ├── raw/                             # Sample rainfall, interview, and GPX templates
│   ├── processed/                       # Processed time-series tables
│   ├── ground_truth/                    # Field GPS perimeter tracks
│   └── interviews/                      # Anonymized qualitative survey logs
│
├── outputs/                             # Generated Maps, Charts, and Civic Dossiers
└── tests/                               # Automated Verification Test Suite
    ├── test_spectral_indices.py         # Unit tests for NDWI / MNDWI
    ├── test_statistics.py               # Unit tests for Mann-Kendall & Sen's slope
    └── test_ground_truth.py             # Unit tests for UTM polygon area & error
```

---

## 3. Quickstart & Execution Guide

### Step 1: Clone Repository & Setup Virtual Environment
```bash
git clone https://github.com/your-username/jaldrishti.git
cd jaldrishti
./setup_env.sh
```

### Step 2: Configure Target Water Body
Edit `config.yaml` with your local site's bounding coordinates (minimum width $\ge 120\text{--}150\text{ meters}$):
```yaml
site:
  name: "Moti Jheel / Local Talab"
  district: "Prayagraj"
  state: "Uttar Pradesh"
  coordinates:
    - [81.8300, 25.4500]
    - [81.8380, 25.4500]
    - [81.8380, 25.4560]
    - [81.8300, 25.4560]
    - [81.8300, 25.4500]
```

### Step 3: Run Automated Verification Tests
```bash
python3 -m unittest discover -s tests -p "test_*.py"
```

---

## 4. Hardware & Open-Source Cost Analysis

| Component | Tool / Data Source | License | Incremental Cost | Execution Environment |
| :--- | :--- | :--- | :--- | :--- |
| **Satellite Imagery** | Copernicus Sentinel-2 L2A | Open Access Policy | **₹0** | Google Earth Engine Cloud |
| **Geospatial Processing** | GEE Python API / GeoPandas | Apache 2.0 / BSD | **₹0** | MacBook Pro 2017 CPU / GEE |
| **Core Remote Sensing ML**| Supervised Random Forest | BSD (scikit-learn) | **₹0** | Local CPU (< 5 sec run) |
| **High-Res Vision AI** | YOLOv8-Seg (Ultralytics) | AGPL-3.0 | **₹0** | Local CPU (Inference) / Free Colab |
| **Meteorological Data** | IMD Gridded Rainfall Data | Open Data (data.gov.in) | **₹0** | Local Python Script |
| **Field Ground-Truthing** | Open GPX Tracker on Mobile | Open Source / Freeware | **₹0** | Existing Student Smartphone |
| **Total Project Cost** | — | — | **₹0 (Target $\le ₹500$)** | — |

---

## 5. NCSC Evaluation Alignment

* **Originality of Concept**: Unifies multi-spectral remote sensing with deep-learning instance segmentation and traditional IKS oral histories into a single automated pipeline.
* **Scientific Methodology**: Replaces subjective visual guesswork with non-parametric Mann-Kendall trend testing, Sen's slope rates, and empirical ground-truth error quantification ($\le 15\%$).
* **Relevance to Theme**: Direct solution for *Sub-Theme 3 (Water Conservation)* and *Sub-Theme 5 (Indian Knowledge Systems)*.
* **Societal Usefulness**: Generates actionable, legally defensible dossiers under Supreme Court mandates (*Hinch Lal Tiwari*) for Gram Panchayats and Urban Local Bodies.

---

## 6. Citation & Legal Notice
All satellite imagery © European Space Agency (ESA) Copernicus Program.  
JalDrishti is licensed under the **MIT License**.
