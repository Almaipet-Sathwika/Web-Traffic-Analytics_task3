from pydantic import BaseModel, Field
from typing import Literal
import pandas as pd
from datetime import datetime

VALID_PAGES = Literal["Home", "Products", "About Us", "Pricing", "Blog", "Contact"]


class TrafficEvent(BaseModel):
    """Pydantic model for validating website traffic log records."""

    event_id: int = Field(..., gt=0)
    session_id: str = Field(..., min_length=3)
    user_id: str = Field(..., min_length=3)
    timestamp: datetime
    page: VALID_PAGES
    time_on_page_seconds: int = Field(..., ge=0)
    sequence_number: int = Field(..., ge=1)


def validate_df(df: pd.DataFrame):
    """Validates each row against the TrafficEvent schema."""
    valid_records = []
    errors = []

    print("Starting validation process...")

    for index, row in df.iterrows():
        try:
            record_dict = row.to_dict()
            if isinstance(record_dict.get("timestamp"), pd.Timestamp):
                record_dict["timestamp"] = record_dict["timestamp"].to_pydatetime()
            record = TrafficEvent(**record_dict)
            valid_records.append(record.model_dump())
        except Exception as e:
            errors.append({"row_index": index, "error": str(e)})

    if errors:
        print(f"Validation: Found {len(errors)} records with structural errors.")
    else:
        print("Validation: All records conform to schema.")

    return pd.DataFrame(valid_records), errors
