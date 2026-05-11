"""
Helpers for answering chat questions from uploaded CSV rate cards.

This module keeps deterministic CSV logic outside Streamlit so local answers
such as vendor lists and best-option comparisons are easy to read and test.

Usage:
    from engine.uploaded_costs import calculate_uploaded_costs, build_comparison_factor_rows
    results = calculate_uploaded_costs(csv_dataframes, quantity)
"""

import re

from engine.category_selector import get_shipment_category
from engine.costing_engine import calculate_total_cost


# Service rate names matching CSV columns
SERVICE_RATE_NAMES = [
    "packaging",
    "sterilization",
    "logistics",
    "quality",
    "warehousing",
]


def get_answer_quantity(question, fallback_quantity):
    """
    Extract quantity from question text.
    
    Searches for a number in the question. Falls back to default if not found.
    
    Args:
        question: User question text
        fallback_quantity: Default quantity if none found in question
    
    Returns:
        int: Quantity to use for calculations
    """
    match = re.search(r"\b\d+\b", question)

    if match:
        return int(match.group())

    return fallback_quantity


def calculate_uploaded_costs(csv_dataframes, quantity):
    """
    Calculate total costs for all uploaded vendor CSVs.
    
    Args:
        csv_dataframes: List of (file_name, DataFrame) tuples
        quantity: Product quantity
    
    Returns:
        List of dicts with file, shipment_category, total_cost
    """
    results = []

    for file_name, df in csv_dataframes:
        row = get_shipment_category(df, quantity)
        total_cost = calculate_total_cost(row, quantity)

        results.append(
            {
                "file": file_name,
                "shipment_category": row.get("shipment_category", "N/A"),
                "total_cost": float(total_cost),
            }
        )

    return results


def get_vendor_name(file_name):
    """
    Extract vendor name from filename.
    
    Strips common suffixes like _quotation_rates.csv, _rates.csv, .csv
    
    Args:
        file_name: CSV filename
    
    Returns:
        str: Clean vendor name
    """
    return (
        file_name
        .replace("_quotation_rates.csv", "")
        .replace("_rates.csv", "")
        .replace(".csv", "")
    )


def get_rate_value(row, rate_name):
    """
    Get rate value for a specific service type.
    
    First checks for simple rate column, then calculates packaging from components.
    
    Args:
        row: DataFrame row
        rate_name: Service rate name (e.g., "packaging", "logistics")
    
    Returns:
        float: Rate value per unit, or None if not found
    """
    simple_column = f"{rate_name}_rate"

    if simple_column in row:
        return float(row[simple_column])

    # Special case for packaging (sum of components)
    if rate_name == "packaging":
        return float(
            row["pouch_rate_per_unit"]
            + row["label_rate_per_unit"]
            + row["carton_rate_per_unit"]
        )

    return None


def find_vendor_matches(question, csv_dataframes):
    """
    Find vendors matching the question.
    
    Matches by vendor name in filename or vendor_id in CSV.
    
    Args:
        question: User question
        csv_dataframes: List of (file_name, DataFrame) tuples
    
    Returns:
        List of matching (file_name, DataFrame) tuples
    """
    question_lower = question.lower()
    vendor_matches = []

    for file_name, df in csv_dataframes:
        vendor_name = get_vendor_name(file_name)

        # Match by filename or vendor name
        if vendor_name.lower() in question_lower or file_name.lower() in question_lower:
            vendor_matches.append((file_name, df))
            continue

        # Match by vendor_id column
        if "vendor_id" in df.columns:
            matched_rows = df[
                df["vendor_id"].astype(str).str.lower().apply(
                    lambda vendor_id: vendor_id in question_lower
                )
            ]

            if not matched_rows.empty:
                vendor_matches.append((file_name, matched_rows))

    return vendor_matches


def build_comparison_factor_rows(csv_dataframes, quantity):
    """
    Build table rows for vendor comparison.
    
    Includes all individual rate factors for each vendor.
    
    Args:
        csv_dataframes: List of (file_name, DataFrame) tuples
        quantity: Product quantity
    
    Returns:
        List of dicts with vendor, file, shipment_category, rates, total_cost
    """
    costs = calculate_uploaded_costs(csv_dataframes, quantity)
    cost_lookup = {cost["file"]: cost for cost in costs}
    table_rows = []

    for file_name, df in csv_dataframes:
        row = get_shipment_category(df, quantity)
        table_row = {
            "vendor": get_vendor_name(file_name),
            "file": file_name,
            "shipment_category": row.get("shipment_category", "N/A"),
        }

        # Add each service rate
        for rate_name in SERVICE_RATE_NAMES:
            rate_value = get_rate_value(row, rate_name)

            if rate_value is not None:
                table_row[f"{rate_name}_rate"] = rate_value

        # Add total cost
        table_row["total_cost"] = cost_lookup[file_name]["total_cost"]
        table_rows.append(table_row)

    return table_rows