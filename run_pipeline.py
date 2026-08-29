import os
import shutil
import sys

# Ensure src directory is in Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from data_generator import generate_raw_logistics_data
from preprocessing_pipeline import run_preprocessing_pipeline
from visualizer import generate_pipeline_visualizations
from generate_doc import generate_doc_report

def main():
    print("==========================================================================")
    print("        WEEK 2 LOGISTICS DATA PREPROCESSING PIPELINE ORCHESTRATOR        ")
    print("==========================================================================")
    
    # Step 1: Generate Raw Data
    print("\n--- STEP 1: Simulating Data Collection & Generating Raw Dataset ---")
    df_raw = generate_raw_logistics_data(num_records=1200, output_path='data/raw_logistics_data.csv')
    
    # Step 2: Run Preprocessing Pipeline
    print("\n--- STEP 2: Executing Data Cleaning & Feature Preprocessing Pipeline ---")
    df_raw, df_clean, audit_stats = run_preprocessing_pipeline(
        input_path='data/raw_logistics_data.csv',
        clean_output_path='data/cleaned_logistics_data.csv',
        ml_output_path='data/preprocessed_ml_ready.csv'
    )
    
    # Step 3: Generate Visualizations
    print("\n--- STEP 3: Generating Visual Verification & Diagnostic Plots ---")
    fig_paths = generate_pipeline_visualizations(df_raw, df_clean, output_dir='reports/figures')
    
    # Step 4: Build Executive Word Document (.docx)
    print("\n--- STEP 4: Generating Executive DOC Report ---")
    primary_doc_path = 'reports/Logistics_Data_Preprocessing_Report.docx'
    generate_doc_report(audit_stats, fig_paths, output_doc_path=primary_doc_path)
    
    # Create accessible copies in workspace root
    root_doc_path1 = 'Logistics_Data_Preprocessing_Report.docx'
    root_doc_path2 = 'Week2_Logistics_Data_Preprocessing_Analysis.docx'
    shutil.copyfile(primary_doc_path, root_doc_path1)
    shutil.copyfile(primary_doc_path, root_doc_path2)
    
    print("\n==========================================================================")
    print("                      PIPELINE EXECUTION COMPLETE!                       ")
    print("==========================================================================")
    print(f"  [+] Raw Dataset:             data/raw_logistics_data.csv")
    print(f"  [+] Cleaned Dataset:         data/cleaned_logistics_data.csv")
    print(f"  [+] ML Encoded/Scaled Data:  data/preprocessed_ml_ready.csv")
    print(f"  [+] Diagnostic Figures:      reports/figures/")
    print(f"  [+] Executive DOC Report:    {root_doc_path1}")
    print(f"  [+] Executive DOC Report:    {root_doc_path2}")
    print("==========================================================================")

if __name__ == '__main__':
    main()
