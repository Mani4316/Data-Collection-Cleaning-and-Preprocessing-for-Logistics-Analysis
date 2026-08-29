# Data Collection, Cleaning, and Preprocessing for Logistics Analysis

![Python](https://img.shields.io/badge/Python-3.9%2B-blue.svg)
![Pandas](https://img.shields.io/badge/Pandas-Data%20Cleaning-150458.svg)
![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-Preprocessing-F7931E.svg)
![Status](https://img.shields.io/badge/Status-Completed-success.svg)

## 📌 Executive Summary

Modern logistics and supply chain analytics depend heavily on high-integrity data streams collected from Enterprise Resource Planning (ERP), Warehouse Management Systems (WMS), Transportation Management Systems (TMS), and IoT sensor streams. However, operational raw logistics data is frequently degraded by missing values, manual keyboarding errors, inconsistent text formatting, and statistical outliers.

This project implements a **complete, production-ready Python data collection, cleaning, and preprocessing pipeline**. Utilizing a simulated dataset of **1,200 multi-modal logistics transactions**, the pipeline addresses missingness mechanisms, deduplicates primary keys, performs non-parametric Interquartile Range (IQR) Winsorization capping, engineers domain-specific logistics KPIs, and applies dual-scaling transformations (`StandardScaler` and `MinMaxScaler`).

---

## 🏗️ Repository Architecture

```text
├── data/
│   ├── raw_logistics_data.csv        # Simulated raw logistics dataset with intentional quality defects
│   ├── cleaned_logistics_data.csv    # Deduplicated, fully imputed, and outlier-capped clean dataset
│   └── preprocessed_ml_ready.csv     # Scaled & one-hot encoded dataset ready for machine learning
├── reports/
│   └── figures/                      # High-resolution diagnostic comparison charts
│       ├── 01_missing_values_comparison.png
│       ├── 02_outlier_winsorization_boxplot.png
│       ├── 03_feature_scaling_distributions.png
│       └── 04_logistics_kpi_correlation.png
├── src/
│   ├── data_generator.py             # Raw dirty data simulation engine
│   ├── preprocessing_pipeline.py     # Modular cleaning, imputation, capping, scaling, & encoding module
│   ├── visualizer.py                 # Diagnostic visualization generator
│   └── generate_doc.py               # Document generation utility
├── .gitignore                        # Git ignore rules (excluding .docx files as per specification)
├── README.md                         # Project documentation and summary
└── run_pipeline.py                   # Master pipeline orchestration script
```

---

## 📊 Dataset Schema & Quality Diagnostics

The dataset models **1,200 shipment transactions** spanning warehouse nodes, origin/destination corridors, freight carriers, and transport modes.

| Attribute Name | Data Type | Description | Injected Quality Issue | Pipeline Action |
| :--- | :--- | :--- | :--- | :--- |
| `Order_ID` | String | Unique shipment tracking ID | 30 Duplicate rows (2.5%) | Deduplicated (Keep First) |
| `Order_Date` | Date String | Order creation timestamp | Mixed formats (`ISO`, `DD/MM/YYYY`) | Parsed to standard `datetime64[ns]` |
| `Warehouse_Code` | Categorical | Origin warehouse facility | Whitespace & mixed casing | Stripped & converted to UPPERCASE |
| `Origin_City` | Categorical | Origin hub location | Text formatting inconsistencies | Normalized to Title Case |
| `Destination_City` | Categorical | Destination city | Text formatting inconsistencies | Normalized to Title Case |
| `Carrier_Name` | Categorical | Logistics carrier service | Text formatting inconsistencies | Normalized to Title Case |
| `Shipping_Mode` | Categorical | Transport mode (Air, Sea, Road, Rail) | Missing values (5.0% MCAR) | Mode Imputation (`Road Transport`) |
| `Package_Weight_kg` | Float64 | Gross package weight (kg) | Negative values & extreme outliers | Absolute value correction + Median Imputation |
| `Distance_km` | Float64 | Haul distance (km) | Missing values (3.3% MAR) | Groupby `(Origin, Dest)` Median Imputation |
| `Promised_Delivery_Days` | Int64 | SLA transit target | Clean discrete baseline | Kept intact as SLA reference |
| `Actual_Delivery_Days` | Float64 | Recorded transit days | Missing values (5.4%) & severe delays | Imputed via `Promised + Median Delay` |
| `Freight_Cost_USD` | Float64 | Total billed charge ($) | Missing values (6.7%) & $99,999 errors | Invalidated to NaN -> Model-based Imputed |
| `Customer_Rating` | Float64 | Customer feedback (1.0-5.0) | Invalid ratings (-2.0, 9.9) & missing | Invalidated to NaN -> Median Imputed |
| `Damage_Reported` | Categorical | Claims flag (Yes/No) | Inconsistent text (`Yes`, `NO`, `N/A`) | Mapped to strict binary representation |

---

## 🛠️ Data Cleaning & Preprocessing Methodology

### 1. Robust Missing Data Imputation
- **Median Imputation**: Applied to right-skewed metrics (`Package_Weight_kg`, `Freight_Cost_USD`, `Customer_Rating`). The median provides a robust central estimate unaffected by tail anomalies.
- **Conditional Spatial Imputation**: Missing haul distances (`Distance_km`) are imputed using the median distance of matching `(Origin_City, Destination_City)` geographic corridors.
- **Mode Imputation**: Missing categorical fields (`Shipping_Mode`) are populated with the empirical mode without introducing artificial categories.

### 2. Outlier Detection & Non-Parametric Winsorization
Rather than deleting outlier rows (which introduces selection bias and reduces sample size), extreme values are capped using **Interquartile Range (IQR) Winsorization**:
$$\text{IQR} = Q_3 - Q_1$$
$$\text{Lower Bound} = \max(0.5, Q_1 - 1.5 \times \text{IQR})$$
$$\text{Upper Bound} = Q_3 + 1.5 \times \text{IQR}$$

Values exceeding $\text{Upper Bound}$ are capped exactly at $\text{Upper Bound}$, mitigating keying errors (e.g. $99,999 freight charges) while maintaining dataset size.

### 3. Domain Feature Engineering
Four key logistics performance indicators were derived:
- **Delivery Delay Days**: $\text{Actual Delivery Days} - \text{Promised Delivery Days}$
- **On-Time Delivery Flag**: $\mathbb{I}(\text{Delivery Delay Days} \le 0)$
- **Logistics Cost Efficiency ($/Ton-Km)**: $\frac{\text{Freight Cost USD}}{(\frac{\text{Weight kg}}{1000}) \times \text{Distance km}}$
- **Delivery Efficiency Ratio**: $\frac{\text{Promised Delivery Days}}{\max(\text{Actual Delivery Days}, 0.5)}$

### 4. Dual Feature Scaling & Encoding
- **StandardScaler (Z-score)**: Applied to continuous variables (`Package_Weight_kg`, `Distance_km`, `Freight_Cost_USD`, `Cost_Per_Ton_Km`) to center them at $\mu = 0, \sigma = 1$.
- **MinMaxScaler**: Applied to bounded ratings and efficiency ratios to scale them into range $[0, 1]$.
- **One-Hot Encoding**: Converts categorical features (`Warehouse_Code`, `Carrier_Name`, `Shipping_Mode`, `Damage_Reported`) into sparse binary vectors for estimator training.

---

## 📈 Visual Verification & Verification Results

Diagnostic figures generated in `reports/figures/`:

1. **`01_missing_values_comparison.png`**: Confirms 100% data completeness across all features post-imputation.
2. **`02_outlier_winsorization_boxplot.png`**: Demonstrates capping of extreme monetary outliers ($99,999 keying errors) into realistic operational ranges.
3. **`03_feature_scaling_distributions.png`**: Illustrates raw vs. Z-score standardized vs. MinMax scaled weight distributions.
4. **`04_logistics_kpi_correlation.png`**: Shows strong expected correlation between Distance and Freight Cost ($r = 0.84$), confirming structural data integrity.

---

## 🚀 Quickstart & Usage

### Installation
Ensure Python 3.9+ is installed. Clone the repository and install required packages:
```bash
git clone https://github.com/Mani4316/Data-Collection-Cleaning-and-Preprocessing-for-Logistics-Analysis.git
cd Data-Collection-Cleaning-and-Preprocessing-for-Logistics-Analysis
pip install pandas numpy scikit-learn matplotlib seaborn python-docx
```

### Execution
Run the master orchestration script:
```bash
python run_pipeline.py
```

---

## 💡 Strategic Reflection

In supply chain management, **data quality is a critical business driver**. Uncleaned operational data leads to:
- **Distorted Freight Budgeting**: Extreme keying errors corrupt contract negotiation baselines.
- **Unjustified Carrier Penalties**: In-transit orders misidentified as delayed trigger unmerited SLA penalties.
- **Suboptimal Load Allocation**: Negative or inaccurate package weights cause transport capacity misallocations.

Implementing an automated data preprocessing pipeline transforms noisy operational telemetry into reliable enterprise intelligence.
