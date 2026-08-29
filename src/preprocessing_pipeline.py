import os
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler, MinMaxScaler

def run_preprocessing_pipeline(input_path='data/raw_logistics_data.csv', 
                               clean_output_path='data/cleaned_logistics_data.csv',
                               ml_output_path='data/preprocessed_ml_ready.csv'):
    """
    Executes a multi-stage logistics data cleaning and preprocessing pipeline.
    Returns audit metrics and summary statistics for reporting.
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Input data file '{input_path}' not found. Run data_generator.py first.")

    os.makedirs(os.path.dirname(clean_output_path), exist_ok=True)
    
    print("[*] Starting Data Cleaning and Preprocessing Pipeline...")
    df_raw = pd.read_csv(input_path)
    audit_stats = {'raw_rows': len(df_raw)}
    
    df = df_raw.copy()
    
    # -------------------------------------------------------------
    # STAGE 1: Deduplication & Text Cleaning
    # -------------------------------------------------------------
    # 1. Deduplication
    dup_count = df.duplicated(subset=['Order_ID']).sum()
    audit_stats['duplicate_records'] = int(dup_count)
    df = df.drop_duplicates(subset=['Order_ID'], keep='first').reset_index(drop=True)
    
    # 2. Text Normalization (casing & stripping)
    string_cols = ['Warehouse_Code', 'Origin_City', 'Destination_City', 'Carrier_Name', 'Shipping_Mode', 'Damage_Reported']
    for col in string_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().str.title()
            # Standardize missing string representation
            df[col] = df[col].replace({'Nan': np.nan, 'None': np.nan, 'N/A': np.nan, '': np.nan})
            
    # Normalize Damage_Reported to strict binary flag
    df['Damage_Reported'] = df['Damage_Reported'].replace({'Yes': 'Yes', 'No': 'No'}).fillna('No')
    
    # Standardize Warehouse_Code formats (e.g. Wh_Alpha -> WH_Alpha)
    df['Warehouse_Code'] = df['Warehouse_Code'].str.upper().str.replace(' ', '')
    
    # Standardize Date parsing
    df['Order_Date'] = pd.to_datetime(df['Order_Date'], errors='coerce', format='mixed')
    # Impute missing order dates with forward fill or mode date
    df['Order_Date'] = df['Order_Date'].ffill().fillna(pd.Timestamp('2026-01-01'))

    # -------------------------------------------------------------
    # STAGE 2: Impossible & Out-of-Range Value Remediation
    # -------------------------------------------------------------
    # Negative package weights are impossible -> convert to positive (if typo) or NaN
    neg_weights = (df['Package_Weight_kg'] < 0).sum()
    audit_stats['negative_weights'] = int(neg_weights)
    df['Package_Weight_kg'] = df['Package_Weight_kg'].apply(lambda x: abs(x) if pd.notnull(x) and x < 0 else x)
    
    # Out-of-bounds ratings (< 1.0 or > 5.0) -> set to NaN
    invalid_ratings = ((df['Customer_Rating'] < 1.0) | (df['Customer_Rating'] > 5.0)).sum()
    audit_stats['invalid_ratings'] = int(invalid_ratings)
    df.loc[(df['Customer_Rating'] < 1.0) | (df['Customer_Rating'] > 5.0), 'Customer_Rating'] = np.nan
    
    # Extreme keying error freight costs (> $20,000) -> set to NaN for robust imputation
    cost_errors = (df['Freight_Cost_USD'] > 20000.0).sum()
    audit_stats['freight_cost_errors'] = int(cost_errors)
    df.loc[df['Freight_Cost_USD'] > 20000.0, 'Freight_Cost_USD'] = np.nan

    # -------------------------------------------------------------
    # STAGE 3: Missing Value Audit & Imputation Strategy
    # -------------------------------------------------------------
    audit_stats['missing_before'] = df.isnull().sum().to_dict()
    
    # Numerical Imputation (Median)
    median_weight = df['Package_Weight_kg'].median()
    df['Package_Weight_kg'] = df['Package_Weight_kg'].fillna(median_weight)
    
    # Distance Imputation (Groupby Origin & Destination median, fallback overall median)
    group_dist = df.groupby(['Origin_City', 'Destination_City'])['Distance_km'].transform('median')
    df['Distance_km'] = df['Distance_km'].fillna(group_dist).fillna(df['Distance_km'].median())
    
    # Actual Delivery Days Imputation (Promised Days + overall median delay)
    median_delay = (df['Actual_Delivery_Days'] - df['Promised_Delivery_Days']).median()
    if pd.isnull(median_delay):
        median_delay = 1.2
    df['Actual_Delivery_Days'] = df['Actual_Delivery_Days'].fillna(df['Promised_Delivery_Days'] + max(0, median_delay))
    
    # Freight Cost Imputation (Distance & Weight model estimate or median)
    median_cost_rate = (df['Freight_Cost_USD'] / (df['Distance_km'] * 0.45 + df['Package_Weight_kg'] * 1.8 + 1e-5)).median()
    estimated_cost = (df['Distance_km'] * 0.45 + df['Package_Weight_kg'] * 1.8 + 50.0) * (median_cost_rate if pd.notnull(median_cost_rate) else 1.0)
    df['Freight_Cost_USD'] = df['Freight_Cost_USD'].fillna(estimated_cost).fillna(df['Freight_Cost_USD'].median())
    
    # Customer Rating Imputation
    df['Customer_Rating'] = df['Customer_Rating'].fillna(df['Customer_Rating'].median())
    
    # Categorical Imputation (Mode)
    mode_shipping_mode = df['Shipping_Mode'].mode()[0] if not df['Shipping_Mode'].mode().empty else 'Road Transport'
    df['Shipping_Mode'] = df['Shipping_Mode'].fillna(mode_shipping_mode)
    
    audit_stats['missing_after'] = df.isnull().sum().to_dict()

    # -------------------------------------------------------------
    # STAGE 4: Outlier Detection & IQR Winsorization (Capping)
    # -------------------------------------------------------------
    outlier_cols = ['Package_Weight_kg', 'Actual_Delivery_Days', 'Freight_Cost_USD']
    outlier_bounds = {}
    
    for col in outlier_cols:
        Q1 = df[col].quantile(0.25)
        Q3 = df[col].quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        
        # Enforce positive non-zero lower bounds where domain requires it
        if col in ['Package_Weight_kg', 'Actual_Delivery_Days', 'Freight_Cost_USD']:
            lower_bound = max(0.5, lower_bound)
            
        outliers_detected = ((df[col] < lower_bound) | (df[col] > upper_bound)).sum()
        outlier_bounds[col] = {
            'Q1': float(Q1), 'Q3': float(Q3), 'IQR': float(IQR),
            'lower_bound': float(lower_bound), 'upper_bound': float(upper_bound),
            'count': int(outliers_detected)
        }
        
        # Perform Capping (Winsorization)
        df[col] = np.clip(df[col], lower_bound, upper_bound)
        
    audit_stats['outlier_bounds'] = outlier_bounds

    # -------------------------------------------------------------
    # STAGE 5: Domain Feature Engineering
    # -------------------------------------------------------------
    # 1. Delivery Delay Days
    df['Delivery_Delay_Days'] = df['Actual_Delivery_Days'] - df['Promised_Delivery_Days']
    # 2. On-Time Delivery Flag
    df['Is_On_Time'] = (df['Delivery_Delay_Days'] <= 0).astype(int)
    # 3. Logistics Cost Efficiency Index ($ per Ton-Km)
    df['Cost_Per_Ton_Km'] = df['Freight_Cost_USD'] / ((df['Package_Weight_kg'] / 1000.0) * df['Distance_km'] + 1e-5)
    # 4. Delivery Efficiency Ratio (Promised / Actual)
    df['Delivery_Efficiency_Ratio'] = (df['Promised_Delivery_Days'] / np.maximum(df['Actual_Delivery_Days'], 0.5)).round(3)

    # Export clean human-readable CSV dataset
    df.to_csv(clean_output_path, index=False)
    print(f"[+] Cleaned dataset saved to '{clean_output_path}' ({len(df)} records).")

    # -------------------------------------------------------------
    # STAGE 6: Normalization, Scaling & Encoding for Analytics/ML
    # -------------------------------------------------------------
    df_ml = df.copy()
    
    # Continuous metrics to Standardize (StandardScaler: mean=0, std=1)
    std_cols = ['Package_Weight_kg', 'Distance_km', 'Freight_Cost_USD', 'Cost_Per_Ton_Km']
    scaler_std = StandardScaler()
    df_ml[std_cols] = scaler_std.fit_transform(df_ml[std_cols])
    
    # Bounded metrics to MinMax Scale (MinMaxScaler: range [0, 1])
    minmax_cols = ['Customer_Rating', 'Delivery_Efficiency_Ratio', 'Promised_Delivery_Days', 'Actual_Delivery_Days']
    scaler_minmax = MinMaxScaler()
    df_ml[minmax_cols] = scaler_minmax.fit_transform(df_ml[minmax_cols])
    
    # One-Hot Encoding for categorical features
    cat_cols_to_encode = ['Warehouse_Code', 'Carrier_Name', 'Shipping_Mode', 'Damage_Reported']
    df_ml_encoded = pd.get_dummies(df_ml, columns=cat_cols_to_encode, drop_first=True)
    
    df_ml_encoded.to_csv(ml_output_path, index=False)
    print(f"[+] ML-ready scaled & encoded dataset saved to '{ml_output_path}'.")

    return df_raw, df, audit_stats

if __name__ == '__main__':
    run_preprocessing_pipeline()
