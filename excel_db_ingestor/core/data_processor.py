"""Data processor for filtering and transforming Excel data."""

import pandas as pd
from typing import List, Dict, Any
from ..models.config import FilterConfig


class DataProcessor:
    """Processes and filters data according to configuration."""
    
    def __init__(self, config):
        """Initialize data processor."""
        self.config = config
    
    def apply_filters(self, df: pd.DataFrame, filters: List[FilterConfig]) -> pd.DataFrame:
        """Apply filters to dataframe."""
        if not filters:
            return df
        
        filtered_df = df.copy()
        
        for filter_config in filters:
            filtered_df = self._apply_filter(filtered_df, filter_config)
        
        return filtered_df
    
    def _apply_filter(self, df: pd.DataFrame, filter_config: FilterConfig) -> pd.DataFrame:
        """Apply a single filter to dataframe."""
        column = filter_config.column
        condition = filter_config.condition
        value = filter_config.value
        case_sensitive = filter_config.case_sensitive
        
        if column not in df.columns:
            # Try case-insensitive column matching
            matching_cols = [col for col in df.columns if col.lower() == column.lower()]
            if matching_cols:
                column = matching_cols[0]
            else:
                raise ValueError(f"Column '{filter_config.column}' not found in data")
        
        if condition == "equals":
            if case_sensitive:
                return df[df[column] == value]
            else:
                return df[df[column].astype(str).str.lower() == str(value).lower()]
        
        elif condition == "not_equals":
            if case_sensitive:
                return df[df[column] != value]
            else:
                return df[df[column].astype(str).str.lower() != str(value).lower()]
        
        elif condition == "contains":
            if case_sensitive:
                return df[df[column].astype(str).str.contains(str(value), na=False)]
            else:
                return df[df[column].astype(str).str.contains(str(value), case=False, na=False)]
        
        elif condition == "not_contains":
            if case_sensitive:
                return df[~df[column].astype(str).str.contains(str(value), na=False)]
            else:
                return df[~df[column].astype(str).str.contains(str(value), case=False, na=False)]
        
        elif condition == "starts_with":
            if case_sensitive:
                return df[df[column].astype(str).str.startswith(str(value), na=False)]
            else:
                return df[df[column].astype(str).str.startswith(str(value), case=False, na=False)]
        
        elif condition == "ends_with":
            if case_sensitive:
                return df[df[column].astype(str).str.endswith(str(value), na=False)]
            else:
                return df[df[column].astype(str).str.endswith(str(value), case=False, na=False)]
        
        elif condition == "greater_than":
            return df[df[column] > value]
        
        elif condition == "greater_than_equal":
            return df[df[column] >= value]
        
        elif condition == "less_than":
            return df[df[column] < value]
        
        elif condition == "less_than_equal":
            return df[df[column] <= value]
        
        elif condition == "is_null":
            return df[df[column].isnull()]
        
        elif condition == "is_not_null":
            return df[df[column].notnull()]
        
        else:
            raise ValueError(f"Unsupported filter condition: {condition}")
    
    def transform_data(self, df: pd.DataFrame, transformations: List[Dict[str, Any]]) -> pd.DataFrame:
        """Apply data transformations."""
        transformed_df = df.copy()
        
        for transform in transformations:
            transform_type = transform.get('type')
            column = transform.get('column')
            
            if transform_type == 'fillna':
                value = transform.get('value', '')
                transformed_df[column] = transformed_df[column].fillna(value)
            
            elif transform_type == 'replace':
                old_value = transform.get('old_value')
                new_value = transform.get('new_value')
                transformed_df[column] = transformed_df[column].replace(old_value, new_value)
            
            elif transform_type == 'strip':
                transformed_df[column] = transformed_df[column].astype(str).str.strip()
            
            elif transform_type == 'lowercase':
                transformed_df[column] = transformed_df[column].astype(str).str.lower()
            
            elif transform_type == 'uppercase':
                transformed_df[column] = transformed_df[column].astype(str).str.upper()
        
        return transformed_df