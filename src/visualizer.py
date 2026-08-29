import os
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np

# Set global aesthetic style
plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
plt.rcParams['font.sans-serif'] = 'DejaVu Sans'
plt.rcParams['axes.edgecolor'] = '#CCCCCC'
plt.rcParams['axes.linewidth'] = 0.8

def generate_pipeline_visualizations(df_raw, df_clean, output_dir='reports/figures'):
    """
    Generates comparison charts illustrating data cleaning and preprocessing effects.
    """
    os.makedirs(output_dir, exist_ok=True)
    generated_figures = {}
    
    print("[*] Generating Data Preprocessing Visualizations...")

    # -------------------------------------------------------------
    # 1. Missing Values Comparison Plot
    # -------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(10, 5), dpi=300)
    
    raw_nulls = df_raw.isnull().sum()
    clean_nulls = df_clean[raw_nulls.index].isnull().sum()
    
    null_df = pd.DataFrame({
        'Raw Dataset (Before Imputation)': raw_nulls,
        'Cleaned Dataset (After Imputation)': clean_nulls
    })
    # Filter features that had missing values
    null_df = null_df[null_df['Raw Dataset (Before Imputation)'] > 0]
    
    null_df.plot(kind='bar', ax=ax, color=['#E74C3C', '#2ECC71'], width=0.7)
    ax.set_title('Missing Value Audit: Before vs. After Imputation Pipeline', fontsize=13, fontweight='bold', pad=15)
    ax.set_xlabel('Logistics Feature Attributes', fontsize=11, labelpad=10)
    ax.set_ylabel('Number of Missing Records', fontsize=11, labelpad=10)
    ax.set_xticklabels(ax.get_xticklabels(), rotation=30, ha='right', fontsize=10)
    ax.grid(axis='y', linestyle='--', alpha=0.7)
    
    for p in ax.patches:
        height = p.get_height()
        if height > 0:
            ax.annotate(f'{int(height)}',
                        (p.get_x() + p.get_width() / 2., height),
                        ha='center', va='bottom', fontsize=9, xytext=(0, 3),
                        textcoords='offset points', fontweight='bold')

    plt.tight_layout()
    fig_path1 = os.path.join(output_dir, '01_missing_values_comparison.png')
    plt.savefig(fig_path1)
    plt.close()
    generated_figures['missing_values'] = fig_path1

    # -------------------------------------------------------------
    # 2. Outlier Capping (Winsorization) Box Plots
    # -------------------------------------------------------------
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), dpi=300)
    
    # Freight Cost USD (Raw with $99,999 vs Cleaned capped)
    # Exclude extreme NaN values in raw for visualization or cap raw view to 5000 for visibility
    raw_cost_subset = df_raw['Freight_Cost_USD'].dropna()
    raw_cost_filtered = raw_cost_subset[raw_cost_subset < 20000] # for legible plotting scale
    
    sns.boxplot(y=raw_cost_filtered, ax=axes[0], color='#E67E22', width=0.3)
    axes[0].set_title('Freight Cost (Raw - Uncapped Outliers)', fontsize=11, fontweight='bold')
    axes[0].set_ylabel('Freight Cost (USD)', fontsize=10)
    
    sns.boxplot(y=df_clean['Freight_Cost_USD'], ax=axes[1], color='#3498DB', width=0.3)
    axes[1].set_title('Freight Cost (Cleaned - Winsorized IQR Capped)', fontsize=11, fontweight='bold')
    axes[1].set_ylabel('Freight Cost (USD)', fontsize=10)
    
    fig.suptitle('Outlier Remediation Comparison: Freight Cost ($ USD)', fontsize=13, fontweight='bold', y=1.02)
    plt.tight_layout()
    fig_path2 = os.path.join(output_dir, '02_outlier_winsorization_boxplot.png')
    plt.savefig(fig_path2)
    plt.close()
    generated_figures['outliers'] = fig_path2

    # -------------------------------------------------------------
    # 3. Feature Scaling Distributions (Raw vs Standardized vs MinMax)
    # -------------------------------------------------------------
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5), dpi=300)
    
    # Raw Package Weight
    sns.histplot(df_clean['Package_Weight_kg'], kde=True, ax=axes[0], color='#1ABC9C', bins=25)
    axes[0].set_title('Raw Weight Distribution (kg)', fontsize=11, fontweight='bold')
    axes[0].set_xlabel('Weight (kg)', fontsize=10)
    
    # Standardized Weight (Z-Score)
    std_weight = (df_clean['Package_Weight_kg'] - df_clean['Package_Weight_kg'].mean()) / df_clean['Package_Weight_kg'].std()
    sns.histplot(std_weight, kde=True, ax=axes[1], color='#9B59B6', bins=25)
    axes[1].set_title('Standardized (StandardScaler: μ=0, σ=1)', fontsize=11, fontweight='bold')
    axes[1].set_xlabel('Z-score Normalized Weight', fontsize=10)
    
    # MinMax Scaled Weight
    minmax_weight = (df_clean['Package_Weight_kg'] - df_clean['Package_Weight_kg'].min()) / (df_clean['Package_Weight_kg'].max() - df_clean['Package_Weight_kg'].min())
    sns.histplot(minmax_weight, kde=True, ax=axes[2], color='#34495E', bins=25)
    axes[2].set_title('Normalized (MinMaxScaler: Range [0, 1])', fontsize=11, fontweight='bold')
    axes[2].set_xlabel('MinMax Scaled Weight', fontsize=10)
    
    fig.suptitle('Feature Transformation & Scaling Method Comparison', fontsize=13, fontweight='bold', y=1.03)
    plt.tight_layout()
    fig_path3 = os.path.join(output_dir, '03_feature_scaling_distributions.png')
    plt.savefig(fig_path3)
    plt.close()
    generated_figures['scaling'] = fig_path3

    # -------------------------------------------------------------
    # 4. Engineered Feature Correlation Matrix Heatmap
    # -------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(8, 6.5), dpi=300)
    
    corr_cols = ['Package_Weight_kg', 'Distance_km', 'Actual_Delivery_Days', 
                 'Freight_Cost_USD', 'Customer_Rating', 'Delivery_Delay_Days', 'Cost_Per_Ton_Km']
    corr_matrix = df_clean[corr_cols].corr()
    
    sns.heatmap(corr_matrix, annot=True, fmt='.2f', cmap='Blues', vmin=-1, vmax=1, 
                cbar_kws={'label': 'Pearson Correlation Coefficient'}, ax=ax, linewidths=0.5)
    
    ax.set_title('Correlation Heatmap of Processed & Engineered Logistics Features', fontsize=12, fontweight='bold', pad=15)
    plt.xticks(rotation=45, ha='right', fontsize=9.5)
    plt.yticks(rotation=0, fontsize=9.5)
    
    plt.tight_layout()
    fig_path4 = os.path.join(output_dir, '04_logistics_kpi_correlation.png')
    plt.savefig(fig_path4)
    plt.close()
    generated_figures['correlation'] = fig_path4

    print(f"[+] All 4 visualizations saved to '{output_dir}'.")
    return generated_figures

if __name__ == '__main__':
    from preprocessing_pipeline import run_preprocessing_pipeline
    df_raw, df_clean, _ = run_preprocessing_pipeline()
    generate_pipeline_visualizations(df_raw, df_clean)
