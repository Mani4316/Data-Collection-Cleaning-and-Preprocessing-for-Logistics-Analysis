import os
import numpy as np
import pandas as pd

def generate_raw_logistics_data(num_records=1200, seed=42, output_path='data/raw_logistics_data.csv'):
    """
    Generates a realistic raw logistics dataset with intentional quality flaws:
    - Missing values (MCAR, MAR)
    - Duplicate records
    - Inconsistent categorical text formatting & casing
    - Numerical outliers & impossible values (e.g. negative weight)
    - String-formatted date and numeric anomalies
    """
    np.random.seed(seed)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # 1. Base primary key: Order IDs (with intentional duplicates)
    base_ids = [f"ORD-{2026000 + i}" for i in range(num_records - 30)]
    # Duplicate 30 IDs randomly
    duplicate_ids = list(np.random.choice(base_ids, size=30, replace=False))
    order_ids = base_ids + duplicate_ids
    np.random.shuffle(order_ids)
    
    # 2. Dates with mixed formats
    date_range = pd.date_range(start='2026-01-01', end='2026-06-30', freq='h')
    random_dates = np.random.choice(date_range, size=num_records)
    
    date_strings = []
    for dt in random_dates:
        p = np.random.rand()
        ts = pd.Timestamp(dt)
        if p < 0.70:
            date_strings.append(ts.strftime('%Y-%m-%d'))
        elif p < 0.85:
            date_strings.append(ts.strftime('%d/%m/%Y'))
        elif p < 0.95:
            date_strings.append(ts.strftime('%B %d, %Y'))
        else:
            date_strings.append(None) # Missing order date
            
    # 3. Categorical variables with dirty formatting
    warehouses_clean = ['WH_Alpha', 'WH_Beta', 'WH_Gamma', 'WH_Delta']
    warehouses_dirty = ['WH_Alpha', 'wh_alpha', '  WH_Alpha ', 'WH_BETA', 'wh_beta', 'WH_Gamma', 'WH_Gamma ', 'WH_Delta', 'wh_delta']
    warehouses = np.random.choice(warehouses_dirty, size=num_records)
    
    origins = np.random.choice(['Chicago, IL', 'Los Angeles, CA', 'New York, NY', 'Dallas, TX', 'Atlanta, GA', 'chicago, il'], size=num_records)
    destinations = np.random.choice(['Seattle, WA', 'Miami, FL', 'Denver, CO', 'Boston, MA', 'Phoenix, AZ', 'miami, fl'], size=num_records)
    
    carriers_dirty = ['FedEx Express', 'fedex express', 'UPS Ground', 'ups ground', 'DHL Supply Chain', 'dhl supply chain', 'USPS Priority', '  FedEx Express']
    carriers = np.random.choice(carriers_dirty, size=num_records)
    
    modes_dirty = ['Air Freight', 'air freight', 'Sea Freight', 'Road Transport', 'road transport', 'Rail Logistics', None]
    shipping_modes = np.random.choice(modes_dirty, size=num_records, p=[0.2, 0.05, 0.25, 0.3, 0.05, 0.1, 0.05])
    
    # 4. Numerical variables with outliers and missing values
    # Package Weight (kg) - normal distribution around 45kg, with negative values & massive outliers
    weights = np.random.normal(loc=45.0, scale=20.0, size=num_records)
    # Add negative weights (impossible values)
    neg_indices = np.random.choice(num_records, size=15, replace=False)
    weights[neg_indices] = -1 * np.abs(weights[neg_indices])
    # Add massive outliers (typing error e.g. 4500kg instead of 45kg)
    outlier_indices = np.random.choice(num_records, size=20, replace=False)
    weights[outlier_indices] = np.random.uniform(2500.0, 7500.0, size=20)
    # Add missing weights
    missing_w_indices = np.random.choice(num_records, size=50, replace=False)
    weights_series = pd.Series(weights)
    weights_series.iloc[missing_w_indices] = np.nan
    
    # Distance (km)
    distances = np.random.uniform(150.0, 4200.0, size=num_records)
    missing_dist_indices = np.random.choice(num_records, size=40, replace=False)
    distances_series = pd.Series(distances)
    distances_series.iloc[missing_dist_indices] = np.nan
    
    # Promised Delivery Days
    promised_days = np.random.choice([1, 2, 3, 5, 7, 10], size=num_records, p=[0.15, 0.25, 0.3, 0.15, 0.1, 0.05])
    
    # Actual Delivery Days = Promised + Noise + Customs/Traffic Delays
    actual_days = promised_days + np.random.exponential(scale=1.5, size=num_records)
    # Severe delay outliers (e.g. 60 - 120 days)
    delay_outliers = np.random.choice(num_records, size=15, replace=False)
    actual_days[delay_outliers] = np.random.uniform(60.0, 115.0, size=15)
    # Missing actual days (in-transit packages)
    missing_actual = np.random.choice(num_records, size=65, replace=False)
    actual_series = pd.Series(actual_days)
    actual_series.iloc[missing_actual] = np.nan
    
    # Freight Cost (USD) - strongly correlated with distance & weight, plus keying errors
    freight_costs = (distances * 0.45) + (np.maximum(weights, 0) * 1.8) + np.random.normal(50, 20, size=num_records)
    # Add extreme monetary outliers ($99,999 keying errors)
    cost_outliers = np.random.choice(num_records, size=12, replace=False)
    freight_costs[cost_outliers] = 99999.00
    # Missing freight costs
    missing_cost = np.random.choice(num_records, size=80, replace=False)
    cost_series = pd.Series(freight_costs)
    cost_series.iloc[missing_cost] = np.nan
    
    # Customer Rating (1.0 to 5.0)
    ratings = np.random.choice([1.0, 2.0, 3.0, 4.0, 5.0, 9.9, -2.0, np.nan], size=num_records, p=[0.05, 0.1, 0.2, 0.35, 0.15, 0.02, 0.01, 0.12])
    
    # Damage Reported
    damage = np.random.choice(['No', 'no', 'NO', 'Yes', 'yes', 'N/A', None], size=num_records, p=[0.75, 0.05, 0.05, 0.08, 0.02, 0.03, 0.02])
    
    # Assemble DataFrame
    df = pd.DataFrame({
        'Order_ID': order_ids,
        'Order_Date': date_strings,
        'Warehouse_Code': warehouses,
        'Origin_City': origins,
        'Destination_City': destinations,
        'Carrier_Name': carriers,
        'Shipping_Mode': shipping_modes,
        'Package_Weight_kg': weights_series,
        'Distance_km': distances_series,
        'Promised_Delivery_Days': promised_days,
        'Actual_Delivery_Days': actual_series,
        'Freight_Cost_USD': cost_series,
        'Customer_Rating': ratings,
        'Damage_Reported': damage
    })
    
    df.to_csv(output_path, index=False)
    print(f"[+] Successfully generated raw logistics dataset with {len(df)} records at '{output_path}'.")
    return df

if __name__ == '__main__':
    generate_raw_logistics_data()
