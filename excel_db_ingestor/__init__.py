"""Excel-DB Ingestor - A Python CLI application for ingesting Excel workbooks as database tables."""

__version__ = "1.0.0"
__author__ = "Data Engineering Team"
__email__ = "team@dataexpert.io"

from .core.ingestor import ExcelDBIngestor
from .models.config import Configuration
from .models.schema import TableSchema, ColumnSchema

__all__ = [
    "ExcelDBIngestor",
    "Configuration",
    "TableSchema",
    "ColumnSchema",
]