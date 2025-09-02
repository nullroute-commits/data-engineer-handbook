"""Excel file validation for the Excel-DB Ingestor application."""

from pathlib import Path
from typing import Dict, List, Any, Optional
import pandas as pd
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from ..models.excel import ExcelWorkbook, ExcelSheet, ExcelColumn
from ..models.config import ExcelConfig


class ExcelValidator:
    """Validates Excel files and provides data quality insights."""
    
    def __init__(self, config: ExcelConfig):
        """Initialize the validator with configuration."""
        self.config = config
    
    def validate_file(self, file_path: Path) -> Dict[str, Any]:
        """Validate an Excel file and return validation results."""
        validation_result = {
            "is_valid": True,
            "errors": [],
            "warnings": [],
            "file_path": str(file_path),
            "file_size_mb": 0,
            "sheet_count": 0,
            "total_rows": 0,
            "total_columns": 0
        }
        
        try:
            # Check file exists
            if not file_path.exists():
                validation_result["is_valid"] = False
                validation_result["errors"].append(f"File does not exist: {file_path}")
                return validation_result
            
            # Check file size
            file_size = file_path.stat().st_size
            validation_result["file_size_mb"] = file_size / (1024 * 1024)
            
            if file_size == 0:
                validation_result["is_valid"] = False
                validation_result["errors"].append("File is empty")
                return validation_result
            
            # Try to load with openpyxl
            try:
                workbook = load_workbook(file_path, read_only=True, data_only=True)
                validation_result["sheet_count"] = len(workbook.sheetnames)
                workbook.close()
            except InvalidFileException as e:
                validation_result["is_valid"] = False
                validation_result["errors"].append(f"Invalid Excel file format: {e}")
                return validation_result
            except Exception as e:
                validation_result["is_valid"] = False
                validation_result["errors"].append(f"Error reading Excel file: {e}")
                return validation_result
            
            # Try to load with pandas for data analysis
            try:
                excel_file = pd.ExcelFile(file_path)
                validation_result["sheet_count"] = len(excel_file.sheet_names)
                
                for sheet_name in excel_file.sheet_names:
                    try:
                        df = pd.read_excel(
                            file_path, 
                            sheet_name=sheet_name,
                            skiprows=self.config.skip_rows,
                            nrows=1000  # Read first 1000 rows for validation
                        )
                        validation_result["total_rows"] += len(df)
                        validation_result["total_columns"] = max(validation_result["total_columns"], len(df.columns))
                        
                        # Check for empty sheets
                        if len(df) == 0:
                            validation_result["warnings"].append(f"Sheet '{sheet_name}' is empty")
                        
                        # Check for completely empty columns
                        empty_cols = df.columns[df.isna().all()].tolist()
                        if empty_cols:
                            validation_result["warnings"].append(f"Sheet '{sheet_name}' has empty columns: {empty_cols}")
                        
                    except Exception as e:
                        validation_result["warnings"].append(f"Error reading sheet '{sheet_name}': {e}")
                
            except Exception as e:
                validation_result["warnings"].append(f"Error analyzing Excel data: {e}")
            
            # Add validation rules
            if validation_result["file_size_mb"] > 100:
                validation_result["warnings"].append("File size is large (>100MB), may impact performance")
            
            if validation_result["sheet_count"] > 20:
                validation_result["warnings"].append("File has many sheets (>20), consider splitting")
            
            if validation_result["total_columns"] > 100:
                validation_result["warnings"].append("File has many columns (>100), consider normalization")
            
        except Exception as e:
            validation_result["is_valid"] = False
            validation_result["errors"].append(f"Unexpected error during validation: {e}")
        
        return validation_result
    
    def validate_sheet(self, sheet: ExcelSheet) -> Dict[str, Any]:
        """Validate a specific Excel sheet."""
        validation_result = {
            "is_valid": True,
            "errors": [],
            "warnings": [],
            "sheet_name": sheet.name,
            "row_count": len(sheet.data) if sheet.data else 0,
            "column_count": len(sheet.columns) if sheet.columns else 0
        }
        
        if not sheet.columns:
            validation_result["is_valid"] = False
            validation_result["errors"].append("No columns found in sheet")
            return validation_result
        
        if not sheet.data:
            validation_result["warnings"].append("Sheet contains no data rows")
        
        # Check column names
        for column in sheet.columns:
            if not column.name or column.name.strip() == "":
                validation_result["warnings"].append("Found column with empty name")
            
            if len(column.name) > 64:
                validation_result["warnings"].append(f"Column name '{column.name}' is very long (>64 chars)")
        
        # Check for duplicate column names
        column_names = [col.name for col in sheet.columns]
        if len(column_names) != len(set(column_names)):
            validation_result["warnings"].append("Duplicate column names detected")
        
        return validation_result
    
    def get_data_quality_score(self, file_path: Path) -> float:
        """Calculate a data quality score (0-100) for the Excel file."""
        validation_result = self.validate_file(file_path)
        
        if not validation_result["is_valid"]:
            return 0.0
        
        score = 100.0
        
        # Deduct points for warnings
        score -= len(validation_result["warnings"]) * 5
        
        # Deduct points for large files
        if validation_result["file_size_mb"] > 50:
            score -= 10
        
        # Deduct points for many sheets
        if validation_result["sheet_count"] > 10:
            score -= 10
        
        # Deduct points for many columns
        if validation_result["total_columns"] > 50:
            score -= 10
        
        return max(0.0, score)
    
    def suggest_improvements(self, file_path: Path) -> List[str]:
        """Suggest improvements for the Excel file."""
        suggestions = []
        validation_result = self.validate_file(file_path)
        
        if not validation_result["is_valid"]:
            suggestions.append("Fix validation errors before proceeding")
            return suggestions
        
        if validation_result["file_size_mb"] > 100:
            suggestions.append("Consider splitting large file into smaller workbooks")
        
        if validation_result["sheet_count"] > 20:
            suggestions.append("Consider consolidating sheets or splitting into multiple files")
        
        if validation_result["total_columns"] > 100:
            suggestions.append("Consider normalizing data structure to reduce columns")
        
        if validation_result["warnings"]:
            suggestions.append("Review and address validation warnings")
        
        if not suggestions:
            suggestions.append("File appears to be well-structured for ingestion")
        
        return suggestions