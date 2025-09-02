"""Data utility functions for the Excel-DB Ingestor application."""

import re
from typing import Any, List, Dict, Optional


def clean_column_name(name: str) -> str:
    """Clean and standardize column name for database use."""
    if not name:
        return "column_1"
    
    # Convert to string and clean
    clean_name = str(name).strip()
    
    # Replace invalid characters
    clean_name = re.sub(r'[^a-zA-Z0-9_]', '_', clean_name)
    
    # Ensure it starts with a letter or underscore
    if clean_name and not clean_name[0].isalpha() and clean_name[0] != '_':
        clean_name = f"col_{clean_name}"
    
    # Handle empty names
    if not clean_name:
        clean_name = "column_1"
    
    # Ensure uniqueness by adding suffix if needed
    return clean_name


def infer_data_type(values: List[Any]) -> str:
    """Infer data type from a list of values."""
    if not values:
        return "text"
    
    # Remove None/NaN values
    non_null_values = [v for v in values if v is not None and str(v).lower() not in ['nan', 'none', '']]
    
    if not non_null_values:
        return "text"
    
    # Check if all values are numeric
    numeric_count = 0
    integer_count = 0
    float_count = 0
    
    for value in non_null_values:
        try:
            float_val = float(value)
            numeric_count += 1
            
            if float_val.is_integer():
                integer_count += 1
            else:
                float_count += 1
        except (ValueError, TypeError):
            pass
    
    # If all values are numeric
    if numeric_count == len(non_null_values):
        if integer_count == len(non_null_values):
            return "integer"
        else:
            return "float"
    
    # Check if all values are dates
    date_count = 0
    for value in non_null_values:
        if _looks_like_date(value):
            date_count += 1
    
    if date_count == len(non_null_values):
        return "date"
    
    # Check if all values are booleans
    boolean_count = 0
    for value in non_null_values:
        if _looks_like_boolean(value):
            boolean_count += 1
    
    if boolean_count == len(non_null_values):
        return "boolean"
    
    # Default to text
    return "text"


def _looks_like_date(value: Any) -> bool:
    """Check if a value looks like a date."""
    if not isinstance(value, str):
        return False
    
    # Common date patterns
    date_patterns = [
        r'\d{4}-\d{2}-\d{2}',  # YYYY-MM-DD
        r'\d{2}/\d{2}/\d{4}',  # MM/DD/YYYY
        r'\d{2}-\d{2}-\d{4}',  # MM-DD-YYYY
        r'\d{1,2}/\d{1,2}/\d{2,4}',  # M/D/YY or M/D/YYYY
        r'\d{1,2}-\d{1,2}-\d{2,4}',  # M-D-YY or M-D-YYYY
    ]
    
    for pattern in date_patterns:
        if re.match(pattern, value):
            return True
    
    return False


def _looks_like_boolean(value: Any) -> bool:
    """Check if a value looks like a boolean."""
    if isinstance(value, bool):
        return True
    
    if isinstance(value, str):
        lower_val = value.lower()
        return lower_val in ['true', 'false', 'yes', 'no', '1', '0', 't', 'f', 'y', 'n']
    
    if isinstance(value, (int, float)):
        return value in [0, 1]
    
    return False


def validate_data_types(data: List[Dict[str, Any]], schema: Dict[str, str]) -> List[str]:
    """Validate data against expected types and return validation errors."""
    errors = []
    
    for row_idx, row in enumerate(data):
        for col_name, expected_type in schema.items():
            if col_name in row:
                value = row[col_name]
                if not _validate_single_value(value, expected_type):
                    errors.append(f"Row {row_idx + 1}, Column '{col_name}': Expected {expected_type}, got {type(value).__name__}")
    
    return errors


def _validate_single_value(value: Any, expected_type: str) -> bool:
    """Validate a single value against expected type."""
    if value is None:
        return True  # Allow null values
    
    if expected_type == "integer":
        try:
            int(value)
            return True
        except (ValueError, TypeError):
            return False
    
    elif expected_type == "float":
        try:
            float(value)
            return True
        except (ValueError, TypeError):
            return False
    
    elif expected_type == "boolean":
        return _looks_like_boolean(value)
    
    elif expected_type == "date":
        return _looks_like_date(value)
    
    elif expected_type == "text":
        return True  # All values can be converted to text
    
    return False


def convert_value_type(value: Any, target_type: str) -> Any:
    """Convert value to target type."""
    if value is None:
        return None
    
    try:
        if target_type == "integer":
            return int(float(value))  # Handle float strings like "123.0"
        elif target_type == "float":
            return float(value)
        elif target_type == "boolean":
            if isinstance(value, bool):
                return value
            elif isinstance(value, str):
                lower_val = value.lower()
                if lower_val in ['true', 'yes', '1', 't', 'y']:
                    return True
                elif lower_val in ['false', 'no', '0', 'f', 'n']:
                    return False
                else:
                    raise ValueError(f"Cannot convert '{value}' to boolean")
            elif isinstance(value, (int, float)):
                return bool(value)
            else:
                raise ValueError(f"Cannot convert {type(value).__name__} to boolean")
        elif target_type == "date":
            if _looks_like_date(value):
                # Simple date parsing - in production, use proper date parsing library
                return str(value)
            else:
                raise ValueError(f"Cannot convert '{value}' to date")
        elif target_type == "text":
            return str(value)
        else:
            return value
    except Exception as e:
        raise ValueError(f"Failed to convert '{value}' to {target_type}: {str(e)}")


def get_column_statistics(values: List[Any]) -> Dict[str, Any]:
    """Get statistical information about a column."""
    if not values:
        return {
            "count": 0,
            "null_count": 0,
            "unique_count": 0,
            "min_value": None,
            "max_value": None,
            "avg_value": None
        }
    
    # Remove None/NaN values
    non_null_values = [v for v in values if v is not None and str(v).lower() not in ['nan', 'none', '']]
    
    stats = {
        "count": len(values),
        "null_count": len(values) - len(non_null_values),
        "unique_count": len(set(str(v) for v in non_null_values))
    }
    
    # Numeric statistics
    numeric_values = []
    for value in non_null_values:
        try:
            numeric_values.append(float(value))
        except (ValueError, TypeError):
            pass
    
    if numeric_values:
        stats["min_value"] = min(numeric_values)
        stats["max_value"] = max(numeric_values)
        stats["avg_value"] = sum(numeric_values) / len(numeric_values)
    else:
        stats["min_value"] = None
        stats["max_value"] = None
        stats["avg_value"] = None
    
    return stats


def detect_outliers(values: List[Any], method: str = "iqr") -> List[Any]:
    """Detect outliers in numeric data."""
    numeric_values = []
    for value in values:
        try:
            numeric_values.append(float(value))
        except (ValueError, TypeError):
            pass
    
    if len(numeric_values) < 4:
        return []
    
    if method == "iqr":
        # Interquartile Range method
        sorted_values = sorted(numeric_values)
        q1 = sorted_values[len(sorted_values) // 4]
        q3 = sorted_values[3 * len(sorted_values) // 4]
        iqr = q3 - q1
        
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr
        
        outliers = [v for v in numeric_values if v < lower_bound or v > upper_bound]
        return outliers
    
    elif method == "zscore":
        # Z-score method
        mean_val = sum(numeric_values) / len(numeric_values)
        variance = sum((x - mean_val) ** 2 for x in numeric_values) / len(numeric_values)
        std_dev = variance ** 0.5
        
        if std_dev == 0:
            return []
        
        outliers = [v for v in numeric_values if abs((v - mean_val) / std_dev) > 3]
        return outliers
    
    return []