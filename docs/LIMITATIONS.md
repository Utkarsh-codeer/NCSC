# Scientific Limitations Register & Scope Boundaries (`LIMITATIONS.md`)

To preserve peer-review defensibility, every resolved and unresolved methodological limitation is tracked centrally in `outputs/reports/limitations_register.json` (`LIM-01` through `LIM-08`) and summarized below.

---

## 1. Active Limitations Register

| ID | Category | Severity | Verified Description & Impact on Interpretation |
| :--- | :--- | :--- | :--- |
| **`LIM-01`** | **Field Validation** | **Critical** | No retrospective `2016–2026` in-situ differential GPS shoreline walks, bathymetric depth soundings, or field water-quality assays (DO, pH, TDS, Chl-a, TSS) exist. Satellites observe 2D planimetric open water/spectral response—not depth, water volume, or potability. |
| **`LIM-02`** | **Reference Labels** | **Critical** | No completed blind human visual photo-interpretation labels over sub-meter (`<= 1 m`) commercial imagery exist yet. All reported accuracy metrics compare predictions against independent 10 m EO products (`ESA WorldCover`, `IO Annual LULC`, `Sentinel-1 SAR`), while `data/validation/stratified_reference_protocol.csv` (`n=300`) awaits external analyst labeling. |
| **`LIM-03`** | **Spatial Resolution** | **Moderate** | Sentinel-2 native `10 m` RGB/NIR and `20 m` SWIR bands introduce shoreline mixed-pixel uncertainty across the narrow (`~105 m`) channels of Moti Jheel (`±320` to `±572 m²` RSS; `±2,050` to `±6,550 m²` coherent bound). |
| **`LIM-04`** | **Boundary Definition** | **Moderate** | Spatial boundaries rely on OpenStreetMap vectors (`ways 33099232, 33099233`; combined `54,420.95 m²`) under ODbL. This vector footprint must **not** be described as volumetric reservoir capacity or official municipal cadastral boundaries. |
| **`LIM-05`** | **Sample Size & Power** | **Moderate** | `n = 11` annual hydrologic observations (`2016–2026`) provide low statistical power for 4-predictor OLS (`df_resid = 6`, Adjusted $R^2 = -0.0174$) and limit asymptotic variance adjustments in Hamed-Rao modified Mann-Kendall. |
| **`LIM-06`** | **Causal Attribution** | **Critical** | Weak meteorological correlation (`JJAS r = -0.074`, `ON r = +0.189`, OLS `p = 0.493`) establishes linear statistical decoupling only; it does **not** prove specific municipal pumping, desilting, canal intake, or encroachment drivers without operational records from Kanpur Jal Sansthan / KMC. |
| **`LIM-07`** | **Meteorological Scale** | **Minor** | NASA POWER MERRA-2 reanalysis represents a `~0.5° × 0.625°` regional cell over Kanpur rather than an on-site automatic weather station or rain gauge. |
| **`LIM-08`** | **Social Data Excluded** | **Resolved** | Template stakeholder files (`data/raw/community_interviews_template.csv` and legacy `community_iks/`) lack verifiable informed consent or primary interview transcripts and are completely excluded. |

---

## 2. Explicitly Prohibited Claims (Module K Governance)

Automated checks (`tests/test_research_qa.py::test_t8_and_t10_pipeline_outputs_audit`) verify that primary pipeline outputs exclude:
1. Treating OSM polygon area (`5.44 ha`) as hydrological "reservoir capacity".
2. Future multi-year surface-area extrapolations (`2027–2035` forecasts) from primary results—because Moti Jheel is an engineered municipal twin reservoir subject to discrete operational control rather than free-running stationary runoff.
3. Misleading loss terminology (`annual_loss_pct`) for a system whose measured post-monsoon extent expanded by `+21,300 -> 44,000 m²` (`+13.48%/yr` Sen's slope).
4. Unsupported water-quality, biodiversity, eutrophication, or causal anthropogenic claims derived without chemical/biological field sampling.
5. Presenting cross-product EO comparisons or Random Forest proxy runs as independent physical ground truth.
6. Treating the external Colab `YOLOv8s-Seg` weights (`0` detections in `8/11` years) as a validated operational detector.

