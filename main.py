import pandas as pd
import os
import data_generator
import cleaner
import validator
import analytics


def run_traffic_pipeline(
    raw_file="raw_data.csv",
    cleaned_file="cleaned_data.csv",
    error_file="validation_errors.csv",
    dashboard_file="dashboard.html",
):
    """Orchestrates the web traffic analytics pipeline."""
    print("==================================================")
    print("WEB TRAFFIC ANALYTICS PIPELINE")
    print("==================================================")

    data_generator.generate_messy_traffic_data(raw_file)
    if not os.path.exists(raw_file):
        print(f"Error: Raw file '{raw_file}' could not be generated.")
        return

    print(f"\n[Step 1] Loading raw traffic logs from '{raw_file}'...")
    df_raw = pd.read_csv(raw_file)
    print(f"Loaded {len(df_raw)} events.")

    print("\n[Step 2] Cleaning and standardizing traffic logs...")
    df_cleaned = cleaner.clean_data(df_raw)
    print(f"Cleaned dataset: {len(df_cleaned)} events.")

    print("\n[Step 3] Running structural validation...")
    df_validated, errors = validator.validate_df(df_cleaned)
    print(f"Validated dataset: {len(df_validated)} events.")

    if errors:
        pd.DataFrame(errors).to_csv(error_file, index=False)
        print(f"Validation errors saved to '{error_file}'.")
    else:
        if os.path.exists(error_file):
            os.remove(error_file)
        print("Zero structural validation errors.")

    df_validated.to_csv(cleaned_file, index=False)
    print(f"Cleaned data saved to '{cleaned_file}'.")

    print("\n[Step 4] Analyzing traffic and building dashboard...")
    df_validated["timestamp"] = pd.to_datetime(df_validated["timestamp"])
    analytics.analyze_traffic(df_validated, dashboard_file)

    print("\n==================================================")
    print("PIPELINE COMPLETED SUCCESSFULLY!")
    print(f"Dashboard: {os.path.abspath(dashboard_file)}")
    print(f"Clean Data: {os.path.abspath(cleaned_file)}")
    print("==================================================")


if __name__ == "__main__":
    run_traffic_pipeline()
