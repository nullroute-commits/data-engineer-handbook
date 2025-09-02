"""Excel analyzer for providing insights and recommendations."""

from typing import Dict, List, Any
from ..models.excel import ExcelWorkbook, ExcelSheet, ExcelColumn


class ExcelAnalyzer:
    """Analyzes Excel workbooks and provides insights and recommendations."""
    
    def analyze_workbook(self, workbook: ExcelWorkbook) -> Dict[str, Any]:
        """Analyze workbook and return comprehensive analysis."""
        analysis = {
            "workbook": self._analyze_workbook_metadata(workbook),
            "sheets": [self._analyze_sheet(sheet) for sheet in workbook.sheets],
            "recommendations": self._generate_workbook_recommendations(workbook),
            "data_quality_score": self._calculate_data_quality_score(workbook)
        }
        
        return analysis
    
    def _analyze_workbook_metadata(self, workbook: ExcelWorkbook) -> Dict[str, Any]:
        """Analyze workbook-level metadata."""
        return {
            "file_path": workbook.file_path,
            "total_sheets": workbook.total_sheets,
            "total_rows": workbook.get_total_rows(),
            "total_columns": workbook.get_total_columns(),
            "file_size_mb": workbook.file_size / (1024 * 1024) if workbook.file_size else None,
            "last_modified": workbook.last_modified,
            "processing_complexity": self._assess_processing_complexity(workbook)
        }
    
    def _analyze_sheet(self, sheet: ExcelSheet) -> Dict[str, Any]:
        """Analyze individual sheet."""
        return {
            "sheet_name": sheet.name,
            "dimensions": f"{sheet.row_count} rows × {sheet.column_count} columns",
            "column_types": {
                "numeric": len(sheet.get_numeric_columns()),
                "text": len(sheet.get_text_columns()),
                "date": len(sheet.get_date_columns()),
                "other": sheet.column_count - len(sheet.get_numeric_columns()) - len(sheet.get_text_columns()) - len(sheet.get_date_columns())
            },
            "data_quality": {
                "total_cells": sheet.row_count * sheet.column_count,
                "null_cells": sum(col.null_count for col in sheet.columns),
                "null_percentage": (sum(col.null_count for col in sheet.columns) / (sheet.row_count * sheet.column_count)) * 100
            },
            "recommendations": sheet._generate_recommendations()
        }
    
    def _assess_processing_complexity(self, workbook: ExcelWorkbook) -> str:
        """Assess the complexity of processing this workbook."""
        total_rows = workbook.get_total_rows()
        total_columns = workbook.get_total_columns()
        total_sheets = workbook.total_sheets
        
        if total_rows > 1000000 or total_columns > 100:
            return "High"
        elif total_rows > 100000 or total_columns > 50:
            return "Medium"
        else:
            return "Low"
    
    def _calculate_data_quality_score(self, workbook: ExcelWorkbook) -> float:
        """Calculate overall data quality score (0-100)."""
        total_score = 0
        total_weight = 0
        
        for sheet in workbook.sheets:
            # Calculate sheet quality score
            sheet_score = self._calculate_sheet_quality_score(sheet)
            weight = sheet.row_count * sheet.column_count
            total_score += sheet_score * weight
            total_weight += weight
        
        if total_weight == 0:
            return 0
        
        return round(total_score / total_weight, 2)
    
    def _calculate_sheet_quality_score(self, sheet: ExcelSheet) -> float:
        """Calculate quality score for a single sheet."""
        if sheet.row_count == 0 or sheet.column_count == 0:
            return 0
        
        # Base score starts at 100
        score = 100.0
        
        # Deduct points for null values
        total_cells = sheet.row_count * sheet.column_count
        null_cells = sum(col.null_count for col in sheet.columns)
        null_percentage = (null_cells / total_cells) * 100
        
        # Deduct up to 30 points for null values
        score -= min(null_percentage * 0.3, 30)
        
        # Deduct points for data type inconsistencies
        type_inconsistencies = self._count_type_inconsistencies(sheet)
        score -= min(type_inconsistencies * 5, 20)
        
        # Deduct points for empty columns
        empty_columns = sum(1 for col in sheet.columns if col.null_count == sheet.row_count)
        score -= empty_columns * 10
        
        return max(score, 0)
    
    def _count_type_inconsistencies(self, sheet: ExcelSheet) -> int:
        """Count potential data type inconsistencies in sheet."""
        inconsistencies = 0
        
        for col in sheet.columns:
            # Check for mixed types in text columns
            if col.data_type == 'object' and col.sample_values:
                # Check if numeric values exist in text columns
                numeric_count = sum(1 for val in col.sample_values if isinstance(val, (int, float)))
                if numeric_count > 0 and numeric_count < len(col.sample_values):
                    inconsistencies += 1
            
            # Check for date-like strings in text columns
            elif col.data_type == 'object' and col.sample_values:
                date_like_count = sum(1 for val in col.sample_values if self._looks_like_date(val))
                if date_like_count > 0 and date_like_count < len(col.sample_values):
                    inconsistencies += 1
        
        return inconsistencies
    
    def _looks_like_date(self, value: Any) -> bool:
        """Check if a value looks like a date string."""
        if not isinstance(value, str):
            return False
        
        # Common date patterns
        date_patterns = [
            r'\d{4}-\d{2}-\d{2}',  # YYYY-MM-DD
            r'\d{2}/\d{2}/\d{4}',  # MM/DD/YYYY
            r'\d{2}-\d{2}-\d{4}',  # MM-DD-YYYY
            r'\d{1,2}/\d{1,2}/\d{2,4}',  # M/D/YY or M/D/YYYY
        ]
        
        import re
        for pattern in date_patterns:
            if re.match(pattern, value):
                return True
        
        return False
    
    def _generate_workbook_recommendations(self, workbook: ExcelWorkbook) -> List[str]:
        """Generate workbook-level recommendations."""
        recommendations = []
        
        # Check for large datasets
        total_rows = workbook.get_total_rows()
        if total_rows > 100000:
            recommendations.append("Large dataset detected - consider batch processing and indexing strategies")
        
        # Check for multiple sheets
        if workbook.total_sheets > 1:
            recommendations.append("Multiple sheets detected - consider processing strategy for each sheet")
        
        # Check for data quality issues
        total_cells = sum(sheet.row_count * sheet.column_count for sheet in workbook.sheets)
        total_nulls = sum(sum(col.null_count for col in sheet.columns) for sheet in workbook.sheets)
        if total_nulls > total_cells * 0.05:
            recommendations.append("High null rate detected - consider data quality investigation")
        
        # Check for potential performance issues
        if workbook.total_sheets > 10:
            recommendations.append("Many sheets detected - consider parallel processing")
        
        # Check for file size optimization
        if workbook.file_size and workbook.file_size > 50 * 1024 * 1024:  # 50MB
            recommendations.append("Large file size - consider data compression or splitting")
        
        return recommendations
    
    def get_column_insights(self, column: ExcelColumn) -> Dict[str, Any]:
        """Get detailed insights for a specific column."""
        insights = column.get_data_type_insights()
        
        # Add additional insights
        insights.update({
            "potential_issues": self._identify_column_issues(column),
            "optimization_suggestions": self._suggest_column_optimizations(column),
            "data_patterns": self._analyze_data_patterns(column)
        })
        
        return insights
    
    def _identify_column_issues(self, column: ExcelColumn) -> List[str]:
        """Identify potential issues with a column."""
        issues = []
        
        # Check for high null rates
        if column.null_count > 0:
            null_rate = (column.null_count / (column.null_count + len(column.sample_values))) * 100
            if null_rate > 20:
                issues.append(f"High null rate: {null_rate:.1f}%")
        
        # Check for data type mismatches
        if column.data_type == 'object' and column.sample_values:
            numeric_count = sum(1 for val in column.sample_values if isinstance(val, (int, float)))
            if numeric_count > 0 and numeric_count < len(column.sample_values):
                issues.append("Mixed data types detected")
        
        # Check for potential primary key candidates
        if column.unique_count == len(column.sample_values) and column.null_count == 0:
            issues.append("Column appears to be a good primary key candidate")
        
        return issues
    
    def _suggest_column_optimizations(self, column: ExcelColumn) -> List[str]:
        """Suggest optimizations for a column."""
        suggestions = []
        
        # Data type optimizations
        if column.suggested_db_type:
            suggestions.append(f"Consider using {column.suggested_db_type} for optimal storage")
        
        # Length optimizations for text columns
        if column.data_type == 'object' and column.avg_value:
            if column.avg_value < 50:
                suggestions.append(f"Text column could be optimized to VARCHAR({int(column.avg_value * 1.5)})")
        
        # Index suggestions
        if column.unique_count == len(column.sample_values):
            suggestions.append("Add UNIQUE constraint for data integrity")
        
        # Default value suggestions
        if column.null_count > 0:
            suggestions.append("Consider adding default values for null handling")
        
        return suggestions
    
    def _analyze_data_patterns(self, column: ExcelColumn) -> Dict[str, Any]:
        """Analyze patterns in column data."""
        patterns = {
            "data_distribution": "uniform",
            "outliers_detected": False,
            "seasonality": False,
            "trends": False
        }
        
        if column.data_type in ['int64', 'float64'] and column.min_value is not None and column.max_value is not None:
            # Check for outliers
            if column.avg_value is not None:
                std_dev = abs(column.max_value - column.min_value) / 4  # Rough estimate
                if abs(column.max_value - column.avg_value) > 2 * std_dev:
                    patterns["outliers_detected"] = True
            
            # Check for trends
            if column.sample_values and len(column.sample_values) > 1:
                sorted_values = sorted(column.sample_values)
                if sorted_values == column.sample_values:
                    patterns["trends"] = "increasing"
                elif sorted_values == list(reversed(column.sample_values)):
                    patterns["trends"] = "decreasing"
        
        return patterns