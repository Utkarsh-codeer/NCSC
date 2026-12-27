# JalDrishti NCSC Defensibility & Viva Voce Guide
**Senior Category (14–17 Years) — Preparation for School, Block, District, State & National Juries**

---

## 1. Golden Rules of NCSC Defense
1. **Never use jargon you cannot explain from first principles**. If you say "Random Forest" or "YOLO", you must be able to draw a decision tree or explain what a bounding mask is on paper.
2. **Honesty over perfection**. If the 10-year trend is statistically insignificant ($p = 0.18$), say: *"Our data shows the water body has maintained dynamic equilibrium without significant shrinkage over the last decade."* A real scientific null result gets full marks; faked results get disqualified.
3. **Always clarify physical boundaries**: We measure **surface area extent**, NOT water depth or water volume. Optical satellites do not have sonar!
4. **Distinguish Correlation from Causation**: A low rainfall correlation *suggests* human impact, but does not *prove* it without ground verification.

---

## 2. Top 10 High-Probability Judge Questions & Defensible Answers

### Q1: "Why did you use Random Forest instead of just NDWI, and why not exclusively YOLO?"
* **Student Answer**:
  > *"Sir/Ma'am, NDWI uses only two spectral bands (Green and NIR) and applies a rigid zero-threshold. In peri-urban areas, built-up surfaces and dark soil edges often produce false positives. Random Forest allows us to feed 8 spectral features—crucially including Shortwave Infrared (SWIR Band 11), which strongly separates built-up surfaces from water—achieving higher accuracy on mixed edge pixels.*
  >
  > *We evaluated YOLO (specifically YOLOv8-Seg for instance segmentation) for high-resolution RGB imagery (such as drone or aerial photos) to map micro-shoreline boundaries. However, standard YOLO only takes 3 RGB channels, discarding the invisible infrared bands (NIR and SWIR) where water absorbs light most distinctively. Therefore, for 10-year Sentinel-2 multispectral remote sensing, Random Forest is physically and scientifically superior, while YOLO is ideal for micro-scale aerial photography."*

### Q2: "How can you be sure the water body is shrinking due to human encroachment and not just less rainfall?"
* **Student Answer**:
  > *"We used a two-step statistical method. First, we ran the non-parametric Mann-Kendall test to determine if the decline in water area was a statistically significant monotonic trend ($p < 0.05$). Second, we obtained 10 years of gridded monsoon rainfall data from IMD and computed the Pearson and Spearman correlation coefficients against our water area time series.*
  >
  > *If the water area decline was climate-driven, we would see a strong positive correlation with rainfall ($r > 0.70$). When the correlation is weak or disconnected ($r < 0.30$) while the water body continuously shrinks, it indicates non-climatic factors—such as catchment blockage, siltation, or human encroachment. We then validated this through oral history interviews with village elders."*

### Q3: "How does Sentinel-2's 10-meter pixel resolution affect your measurement accuracy?"
* **Student Answer**:
  > *"Each Sentinel-2 pixel covers $10\text{ m} \times 10\text{ m} = 100\text{ m}^2$. For a water body spanning $150\text{ meters}$ across, we have at least 15 contiguous pixels across the transect, which satisfies our minimum spatial threshold.*
  >
  > *However, along the shoreline, pixels contain a mixture of water, mud, and grass. This creates an inherent boundary uncertainty of approximately $\pm 5\text{ to } 10\%$. To validate this, we conducted an empirical ground-truth walk with a GPS logger along the exact waterline on a satellite pass day, re-projected the coordinates to UTM Zone 44N, and computed the polygon area using the Shoelace formula. Our satellite estimate matched the ground measurement within an acceptable error margin of 8.4%."*

### Q4: "What is Indian Knowledge Systems (IKS) doing in a remote sensing AI project?"
* **Student Answer**:
  > *"Satellites provide continuous data from 2015 onwards, but community water bodies have existed for centuries. Through structured interviews with village elders (Sub-Theme 5), we documented traditional catchment channels (*nallahs*), historical water persistence, and traditional community desilting practices (*shramdaan*).*
  >
  > *This oral ecological history gave us the historical baseline that predates satellite archives and helped us identify why the water body began shrinking—specifically when traditional feeder channels were paved over or severed."*

### Q5: "What is the Mann-Kendall test and why didn't you just use standard linear regression?"
* **Student Answer**:
  > *"Standard linear regression (Ordinary Least Squares) assumes that data is normally distributed and is heavily distorted by extreme outliers, like flood years. The Mann-Kendall test is non-parametric: it only compares whether values in successive years are greater or smaller, producing a Kendall's Tau statistic ($S$). Combined with Sen's slope estimator, which takes the median of all pairwise slopes, it provides a robust, outlier-resistant rate of change ($\text{m}^2/\text{year}$) without making false statistical assumptions."*

---

## 3. Formulas Cheat-Sheet for Oral Defense

1. **NDWI (McFeeters, 1996)**:
   $$\text{NDWI} = \frac{\text{Green (B3)} - \text{NIR (B8)}}{\text{Green (B3)} + \text{NIR (B8)}}$$
2. **MNDWI (Xu, 2006)**:
   $$\text{MNDWI} = \frac{\text{Green (B3)} - \text{SWIR1 (B11)}}{\text{Green (B3)} + \text{SWIR1 (B11)}}$$
3. **Gini Impurity for Decision Tree Split**:
   $$I_G = 1 - (p_{\text{water}}^2 + p_{\text{non-water}}^2)$$
4. **Mann-Kendall $S$ Statistic**:
   $$S = \sum_{k=1}^{n-1}\sum_{j=k+1}^n \text{sgn}(x_j - x_k)$$
5. **Sen's Slope Estimator**:
   $$\beta = \text{Median}\left( \frac{x_j - x_k}{j - k} \right)$$
6. **Validation Error Percentage**:
   $$\text{Error} (\%) = \frac{|A_{\text{satellite}} - A_{\text{ground}}|}{A_{\text{ground}}} \times 100\%$$
