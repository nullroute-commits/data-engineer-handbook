"""Excel file processor for the Excel-DB Ingestor application."""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Union, Any, Tuple
from pathlib import Path
import logging
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from ..models.excel import ExcelWorkbook, ExcelSheet, ExcelColumn
from ..models.config import ExcelConfig

logger = logging.getLogger(__name__)


class ExcelProcessor:
    """Process Excel files and extract data with metadata."""
    
    def __init__(self, config: ExcelConfig):
        """Initialize Excel processor."""
        self.config = config
        self._supported_extensions = {'.xlsx', '.xls', '.xlsm', '.xlsb'}
    
    def load_workbook(self, file_path: Union[str, Path]) -> ExcelWorkbook:
        """Load Excel workbook and extract metadata."""
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Excel file not found: {file_path}")
        
        if file_path.suffix.lower() not in self._supported_extensions:
            raise ValueError(f"Unsupported file extension: {file_path.suffix}")
        
        try:
            # Load with openpyxl for metadata
            wb = load_workbook(file_path, read_only=True, data_only=True)
            
            # Get file information
            file_size = file_path.stat().st_size
            last_modified = pd.Timestamp(file_path.stat().st_mtime, unit='s').isoformat()
            
            # Process each sheet
            sheets = []
            for sheet_name in wb.sheetnames:
                try:
                    sheet = self._process_sheet(file_path, sheet_name)
                    sheets.append(sheet)
                except Exception as e:
                    logger.warning(f"Failed to process sheet '{sheet_name}': {str(e)}")
                    continue
            
            wb.close()
            
            if not sheets:
                raise ValueError("No valid sheets found in workbook")
            
            return ExcelWorkbook(
                file_path=str(file_path),
                sheets=sheets,
                total_sheets=len(sheets),
                file_size=file_size,
                last_modified=last_modified
            )
            
        except Exception as e:
            logger.error(f"Failed to load workbook: {str(e)}")
            raise
    
    def _process_sheet(self, file_path: Path, sheet_name: str) -> ExcelSheet:
        """Process individual Excel sheet."""
        # Read sheet with pandas for data analysis
        df = pd.read_excel(
            file_path,
            sheet_name=sheet_name,
            header=self.config.header_row,
            skiprows=self.config.skip_rows,
            nrows=self.config.max_rows
        )
        
        # Clean column names
        df.columns = self._clean_column_names(df.columns)
        
        # Analyze columns
        columns = []
        for i, col_name in enumerate(df.columns):
            column = self._analyze_column(df, col_name, i)
            columns.append(column)
        
        return ExcelSheet(
            name=sheet_name,
            columns=columns,
            row_count=len(df),
            column_count=len(df.columns),
            has_headers=True,
            header_row=self.config.header_row,
            skip_rows=self.config.skip_rows,
            data_start_row=self.config.header_row + 1
        )
    
    def _clean_column_names(self, column_names: pd.Index) -> List[str]:
        """Clean and standardize column names."""
        cleaned_names = []
        
        for name in column_names:
            if pd.isna(name):
                cleaned_names.append(f"Column_{len(cleaned_names) + 1}")
            else:
                # Convert to string and clean
                clean_name = str(name).strip()
                # Replace invalid characters
                clean_name = clean_name.replace(' ', '_').replace('-', '_')
                clean_name = ''.join(c for c in clean_name if c.isalnum() or c == '_')
                # Ensure it starts with a letter or underscore
                if clean_name and not clean_name[0].isalpha() and clean_name[0] != '_':
                    clean_name = f"col_{clean_name}"
                # Handle empty names
                if not clean_name:
                    clean_name = f"Column_{len(cleaned_names) + 1}"
                
                cleaned_names.append(clean_name)
        
        return cleaned_names
    
    def _analyze_column(self, df: pd.DataFrame, col_name: str, position: int) -> ExcelColumn:
        """Analyze column data and generate metadata."""
        column_data = df[col_name]
        
        # Basic statistics
        null_count = column_data.isnull().sum()
        unique_count = column_data.nunique()
        data_type = str(column_data.dtype)
        
        # Sample values (non-null)
        non_null_data = column_data.dropna()
        sample_size = min(10, len(non_null_data))
        sample_values = non_null_data.head(sample_size).tolist()
        
        # Type-specific analysis
        min_value = None
        max_value = None
        avg_value = None
        suggested_db_type = None
        
        if data_type in ['int64', 'float64']:
            min_value = float(column_data.min()) if not column_data.empty else None
            max_value = float(column_data.max()) if not column_data.empty else None
            avg_value = float(column_data.mean()) if not column_data.empty else None
            
            # Suggest database type
            if data_type == 'int64':
                if min_value is not None and max_value is not None:
                    if -128 <= min_value <= 127 and -128 <= max_value <= 127:
                        suggested_db_type = "TINYINT"
                    elif -32768 <= min_value <= 32767 and -32768 <= max_value <= 32767:
                        suggested_db_type = "SMALLINT"
                    elif -2147483648 <= min_value <= 2147483647 and -2147483648 <= max_value <= 2147483647:
                        suggested_db_type = "INTEGER"
                    else:
                        suggested_db_type = "BIGINT"
                else:
                    suggested_db_type = "INTEGER"
            else:  # float64
                suggested_db_type = "DECIMAL(15,6)"
        
        elif data_type == 'object':
            # Text column analysis
            if non_null_data.empty:
                avg_value = 0
            else:
                # Calculate average string length
                string_lengths = non_null_data.astype(str).str.len()
                avg_value = float(string_lengths.mean())
            
            # Suggest database type
            if avg_value and avg_value < 255:
                suggested_db_type = f"VARCHAR({int(avg_value * 1.5)})"
            else:
                suggested_db_type = "TEXT"
        
        elif data_type.startswith('datetime64'):
            suggested_db_type = "TIMESTAMP"
        elif data_type == 'bool':
            suggested_db_type = "BOOLEAN"
        
        return ExcelColumn(
            name=col_name,
            position=position,
            data_type=data_type,
            sample_values=sample_values,
            null_count=int(null_count),
            unique_count=int(unique_count),
            min_value=min_value,
            max_value=max_value,
            avg_value=avg_value,
            suggested_db_type=suggested_db_type
        )
    
    def get_sheet_data(self, file_path: Union[str, Path], sheet_name: str) -> pd.DataFrame:
        """Get raw data from specific sheet."""
        file_path = Path(file_path)
        
        try:
            df = pd.read_excel(
                file_path,
                sheet_name=sheet_name,
                header=self.config.header_row,
                skiprows=self.config.skip_rows,
                nrows=self.config.max_rows
            )
            
            # Clean column names
            df.columns = self._clean_column_names(df.columns)
            
            return df
            
        except Exception as e:
            logger.error(f"Failed to read sheet '{sheet_name}': {str(e)}")
            raise
    
    def get_sheet_names(self, file_path: Union[str, Path]) -> List[str]:
        """Get list of sheet names from workbook."""
        file_path = Path(file_path)
        
        try:
            wb = load_workbook(file_path, read_only=True)
            sheet_names = wb.sheetnames
            wb.close()
            return sheet_names
        except Exception as e:
            logger.error(f"Failed to get sheet names: {str(e)}")
            raise
    
    def validate_file(self, file_path: Union[str, Path]) -> Tuple[bool, List[str]]:
        """Validate Excel file and return validation results."""
        file_path = Path(file_path)
        errors = []
        
        # Check file existence
        if not file_path.exists():
            errors.append(f"File does not exist: {file_path}")
            return False, errors
        
        # Check file extension
        if file_path.suffix.lower() not in self._supported_extensions:
            errors.append(f"Unsupported file extension: {file_path.suffix}")
            return False, errors
        
        # Check file size
        try:
            file_size = file_path.stat().st_size
            if file_size == 0:
                errors.append("File is empty")
                return False, errors
            if file_size > 100 * 1024 * 1024:  # 100MB limit
                errors.append("File size exceeds 100MB limit")
        except Exception as e:
            errors.append(f"Could not read file size: {str(e)}")
        
        # Try to open workbook
        try:
            wb = load_workbook(file_path, read_only=True)
            if not wb.sheetnames:
                errors.append("Workbook contains no sheets")
            wb.close()
        except Exception as e:
            errors.append(f"Could not open workbook: {str(e)}")
            return False, errors
        
        return len(errors) == 0, errors
    
    def get_file_info(self, file_path: Union[str, Path]) -> Dict[str, Any]:
        """Get comprehensive file information."""
        file_path = Path(file_path)
        
        try:
            info = {
                "file_path": str(file_path),
                "file_name": file_path.name,
                "file_size_bytes": file_path.stat().st_size,
                "file_size_mb": file_path.stat().st_size / (1024 * 1024),
                "last_modified": pd.Timestamp(file_path.stat().st_mtime, unit='s').isoformat(),
                "extension": file_path.suffix.lower(),
                "is_valid": False,
                "validation_errors": [],
                "sheet_count": 0,
                "sheet_names": []
            }
            
            # Validate file
            is_valid, errors = self.validate_file(file_path)
            info["is_valid"] = is_valid
            info["validation_errors"] = errors
            
            if is_valid:
                # Get sheet information
                sheet_names = self.get_sheet_names(file_path)
                info["sheet_count"] = len(sheet_names)
                info["sheet_names"] = sheet_names
            
            return info
            
        except Exception as e:
            logger.error(f"Failed to get file info: {str(e)}")
            raise