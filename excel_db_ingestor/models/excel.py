"""Excel-specific models for the Excel-DB Ingestor application."""

from typing import Dict, List, Optional, Union, Any
from pydantic import BaseModel, Field, validator
import pandas as pd
import numpy as np


class ExcelColumn(BaseModel):
    """Excel column information and metadata."""
    name: str
    position: int
    data_type: str
    sample_values: List[Any]
    null_count: int
    unique_count: int
    min_value: Optional[Union[str, int, float]] = None
    max_value: Optional[Union[str, int, float]] = None
    avg_value: Optional[float] = None
    suggested_db_type: Optional[str] = None
    
    @validator("sample_values")
    def validate_sample_values(cls, v):
        """Ensure sample values are not empty."""
        if not v:
            raise ValueError("Sample values cannot be empty")
        return v
    
    def get_data_type_insights(self) -> Dict[str, Any]:
        """Get insights about the column's data type."""
        insights = {
            "original_type": self.data_type,
            "null_percentage": (self.null_count / (self.null_count + len(self.sample_values))) * 100,
            "uniqueness_percentage": (self.unique_count / (self.null_count + len(self.sample_values))) * 100,
            "value_range": None,
            "recommendations": []
        }
        
        # Calculate value range for numeric types
        if self.data_type in ['int64', 'float64'] and self.min_value is not None and self.max_value is not None:
            insights["value_range"] = f"{self.min_value} to {self.max_value}"
        
        # Generate recommendations
        if self.null_count > 0:
            insights["recommendations"].append("Consider making column nullable or providing default values")
        
        if self.unique_count == len(self.sample_values):
            insights["recommendations"].append("Column appears to be unique - consider adding UNIQUE constraint")
        
        if self.data_type == 'object' and self.avg_value and self.avg_value < 50:
            insights["recommendations"].append("Short text column - consider VARCHAR with appropriate length")
        
        return insights


class ExcelSheet(BaseModel):
    """Excel sheet information and metadata."""
    name: str
    columns: List[ExcelColumn]
    row_count: int
    column_count: int
    has_headers: bool = True
    header_row: int = 0
    skip_rows: int = 0
    data_start_row: int = 1
    
    @validator("columns")
    def validate_columns(cls, v):
        """Validate sheet columns."""
        if not v:
            raise ValueError("Sheet must have at least one column")
        
        # Check for duplicate column names
        column_names = [col.name for col in v]
        if len(column_names) != len(set(column_names)):
            raise ValueError("Duplicate column names are not allowed")
        
        return v
    
    def get_column_by_name(self, name: str) -> Optional[ExcelColumn]:
        """Get column by name (case-insensitive)."""
        for column in self.columns:
            if column.name.lower() == name.lower():
                return column
        return None
    
    def get_numeric_columns(self) -> List[ExcelColumn]:
        """Get columns with numeric data types."""
        return [col for col in self.columns if col.data_type in ['int64', 'float64']]
    
    def get_text_columns(self) -> List[ExcelColumn]:
        """Get columns with text data types."""
        return [col for col in self.columns if col.data_type == 'object']
    
    def get_date_columns(self) -> List[ExcelColumn]:
        """Get columns with date/time data types."""
        return [col for col in self.columns if col.data_type in ['datetime64[ns]', 'date']]
    
    def get_summary_statistics(self) -> Dict[str, Any]:
        """Get comprehensive summary statistics for the sheet."""
        return {
            "sheet_name": self.name,
            "dimensions": f"{self.row_count} rows × {self.column_count} columns",
            "column_types": {
                "numeric": len(self.get_numeric_columns()),
                "text": len(self.get_text_columns()),
                "date": len(self.get_date_columns()),
                "other": self.column_count - len(self.get_numeric_columns()) - len(self.get_text_columns()) - len(self.get_date_columns())
            },
            "data_quality": {
                "total_cells": self.row_count * self.column_count,
                "null_cells": sum(col.null_count for col in self.columns),
                "null_percentage": (sum(col.null_count for col in self.columns) / (self.row_count * self.column_count)) * 100
            },
            "recommendations": self._generate_recommendations()
        }
    
    def _generate_recommendations(self) -> List[str]:
        """Generate recommendations for data processing."""
        recommendations = []
        
        # Check for potential primary key candidates
        unique_columns = [col for col in self.columns if col.unique_count == self.row_count]
        if unique_columns:
            recommendations.append(f"Column(s) {[col.name for col in unique_columns]} could serve as primary key(s)")
        
        # Check for data type optimization opportunities
        text_columns = self.get_text_columns()
        for col in text_columns:
            if col.avg_value and col.avg_value < 100:
                recommendations.append(f"Column '{col.name}' could be optimized to VARCHAR({int(col.avg_value * 1.5)})")
        
        # Check for missing data patterns
        high_null_columns = [col for col in self.columns if col.null_count > self.row_count * 0.1]
        if high_null_columns:
            recommendations.append(f"Columns {[col.name for col in high_null_columns]} have high null rates - consider data quality investigation")
        
        return recommendations


class ExcelWorkbook(BaseModel):
    """Excel workbook information and metadata."""
    file_path: str
    sheets: List[ExcelSheet]
    total_sheets: int
    file_size: Optional[int] = None
    last_modified: Optional[str] = None
    
    @validator("sheets")
    def validate_sheets(cls, v):
        """Validate workbook sheets."""
        if not v:
            raise ValueError("Workbook must have at least one sheet")
        
        # Check for duplicate sheet names
        sheet_names = [sheet.name for sheet in v]
        if len(sheet_names) != len(set(sheet_names)):
            raise ValueError("Duplicate sheet names are not allowed")
        
        return v
    
    def get_sheet_by_name(self, name: str) -> Optional[ExcelSheet]:
        """Get sheet by name."""
        for sheet in self.sheets:
            if sheet.name == name:
                return sheet
        return None
    
    def get_sheet_names(self) -> List[str]:
        """Get list of all sheet names."""
        return [sheet.name for sheet in self.sheets]
    
    def get_total_rows(self) -> int:
        """Get total number of rows across all sheets."""
        return sum(sheet.row_count for sheet in self.sheets)
    
    def get_total_columns(self) -> int:
        """Get total number of columns across all sheets."""
        return sum(sheet.column_count for sheet in self.sheets)
    
    def get_workbook_summary(self) -> Dict[str, Any]:
        """Get comprehensive workbook summary."""
        return {
            "file_path": self.file_path,
            "total_sheets": self.total_sheets,
            "total_rows": self.get_total_rows(),
            "total_columns": self.get_total_columns(),
            "file_size_mb": self.file_size / (1024 * 1024) if self.file_size else None,
            "sheets": [sheet.get_summary_statistics() for sheet in self.sheets],
            "processing_recommendations": self._generate_processing_recommendations()
        }
    
    def _generate_processing_recommendations(self) -> List[str]:
        """Generate recommendations for workbook processing."""
        recommendations = []
        
        # Check for large datasets
        total_rows = self.get_total_rows()
        if total_rows > 100000:
            recommendations.append("Large dataset detected - consider batch processing and indexing strategies")
        
        # Check for multiple sheets
        if self.total_sheets > 1:
            recommendations.append("Multiple sheets detected - consider processing strategy for each sheet")
        
        # Check for data quality issues
        total_cells = sum(sheet.row_count * sheet.column_count for sheet in self.sheets)
        total_nulls = sum(sum(col.null_count for col in sheet.columns) for sheet in self.sheets)
        if total_nulls > total_cells * 0.05:
            recommendations.append("High null rate detected - consider data quality investigation")
        
        return recommendations