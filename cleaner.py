import pandas as pd
import numpy as np

PAGE_ALIASES = {
    "home": "Home",
    "products": "Products",
    "about us": "About Us",
    "about  us": "About Us",
    "pricing": "Pricing",
    "blog": "Blog",
    "contact": "Contact",
}


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """Applies cleaning steps to website traffic log data."""
    print("Starting traffic log cleaning...")
    df = deduplicate(df)
    df = standardize_pages(df)
    df = standardize_strings(df, ["session_id", "user_id"])
    df = standardize_numeric(df, ["event_id", "time_on_page_seconds", "sequence_number"])
    df = standardize_timestamps(df)
    df = handle_missing_values(df)
    df = sort_sessions(df)
    print("Traffic log cleaning completed.")
    return df


def deduplicate(df: pd.DataFrame) -> pd.DataFrame:
    initial = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    df = df.drop_duplicates(subset=["event_id"], keep="first").reset_index(drop=True)
    print(f"Deduplication: Removed {initial - len(df)} duplicate entries.")
    return df


def standardize_pages(df: pd.DataFrame) -> pd.DataFrame:
    if "page" not in df.columns:
        return df
    df["page"] = df["page"].astype(str).str.strip()
    normalized = df["page"].str.lower().replace(PAGE_ALIASES)
    df["page"] = normalized.where(
        normalized.isin(PAGE_ALIASES.values()),
        df["page"].str.title().replace({"About us": "About Us"}),
    )
    print("Page Standardization: Normalized page names to canonical labels.")
    return df


def standardize_strings(df: pd.DataFrame, columns: list) -> pd.DataFrame:
    for col in columns:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()
    print(f"String Standardization: Cleaned columns {columns}.")
    return df


def standardize_numeric(df: pd.DataFrame, columns: list) -> pd.DataFrame:
    for col in columns:
        if col in df.columns:
            if df[col].dtype == object:
                df[col] = df[col].astype(str).str.strip()
            df[col] = df[col].replace(
                ["NaN", "N/A", "nan", "none", "None", "", np.nan], np.nan
            )
            df[col] = pd.to_numeric(df[col], errors="coerce")
    print(f"Numeric Standardization: Converted columns {columns}.")
    return df


def standardize_timestamps(df: pd.DataFrame) -> pd.DataFrame:
    if "timestamp" not in df.columns:
        return df
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    print("Timestamp Standardization: Parsed timestamps to datetime.")
    return df


def handle_missing_values(df: pd.DataFrame) -> pd.DataFrame:
    df = df.replace(["NaN", "N/A", "nan", "none", "None", ""], np.nan)

    if "time_on_page_seconds" in df.columns:
        median_time = df["time_on_page_seconds"].median()
        if pd.isna(median_time):
            median_time = 60
        df["time_on_page_seconds"] = (
            df["time_on_page_seconds"].fillna(median_time).astype(int)
        )

    if "sequence_number" in df.columns:
        df["sequence_number"] = df["sequence_number"].fillna(1).astype(int)

    df = df.dropna(subset=["event_id", "session_id", "page", "timestamp"])
    df["event_id"] = df["event_id"].astype(int)
    print("Missing Values: Imputed numeric fields and dropped invalid records.")
    return df


def sort_sessions(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(["session_id", "sequence_number", "timestamp"]).reset_index(
        drop=True
    )
    return df
