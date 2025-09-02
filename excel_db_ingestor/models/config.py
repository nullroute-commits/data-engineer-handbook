"""Configuration models for the Excel-DB Ingestor application."""

from typing import Dict, List, Optional, Union
from pathlib import Path
from pydantic import BaseModel, Field, validator
from enum import Enum


class DatabaseType(str, Enum):
    """Supported database types."""
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    SQLITE = "sqlite"


class DatabaseConfig(BaseModel):
    """Database connection configuration."""
    type: DatabaseType
    host: Optional[str] = "localhost"
    port: Optional[int] = None
    database: str
    username: Optional[str] = None
    password: Optional[str] = None
    connection_string: Optional[str] = None
    
    @validator("port", pre=True, always=True)
    def set_default_port(cls, v, values):
        """Set default port based on database type."""
        if v is None:
            if values.get("type") == DatabaseType.POSTGRESQL:
                return 5432
            elif values.get("type") == DatabaseType.MYSQL:
                return 3306
        return v
    
    @validator("connection_string", pre=True, always=True)
    def build_connection_string(cls, v, values):
        """Build connection string if not provided."""
        if v is None:
            db_type = values.get("type")
            if db_type == DatabaseType.SQLITE:
                return f"sqlite:///{values.get('database')}"
            elif db_type in [DatabaseType.POSTGRESQL, DatabaseType.MYSQL]:
                host = values.get("host", "localhost")
                port = values.get("port")
                db_name = values.get("database")
                username = values.get("username")
                password = values.get("password")
                
                if username and password:
                    return f"{db_type}://{username}:{password}@{host}:{port}/{db_name}"
                elif username:
                    return f"{db_type}://{username}@{host}:{port}/{db_name}"
                else:
                    return f"{db_type}://{host}:{port}/{db_name}"
        return v


class ExcelConfig(BaseModel):
    """Excel file processing configuration."""
    default_sheet: Optional[str] = None
    skip_rows: int = 0
    header_row: int = 0
    max_rows: Optional[int] = None
    sheet_names: Optional[List[str]] = None


class DataTypeConfig(BaseModel):
    """Data type configuration for columns."""
    column_name: str
    target_type: str
    nullable: bool = True
    default_value: Optional[Union[str, int, float, bool]] = None
    length: Optional[int] = None
    precision: Optional[int] = None
    scale: Optional[int] = None


class FilterConfig(BaseModel):
    """Data filtering configuration."""
    column: str
    condition: str = Field(..., description="Filter condition: equals, not_equals, contains, greater_than, less_than, etc.")
    value: Union[str, int, float, bool]
    case_sensitive: bool = True


class Configuration(BaseModel):
    """Main configuration model."""
    database: DatabaseConfig
    excel: ExcelConfig
    data_types: Optional[Dict[str, DataTypeConfig]] = None
    filters: Optional[List[FilterConfig]] = None
    output_table: Optional[str] = None
    batch_size: int = 1000
    create_indexes: bool = True
    create_constraints: bool = True
    
    class Config:
        """Pydantic configuration."""
        extra = "forbid"
        validate_assignment = True
    
    @classmethod
    def from_file(cls, file_path: Union[str, Path]) -> "Configuration":
        """Load configuration from file."""
        import yaml
        import json
        
        file_path = Path(file_path)
        
        if file_path.suffix.lower() in [".yml", ".yaml"]:
            with open(file_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
        elif file_path.suffix.lower() == ".json":
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        else:
            raise ValueError(f"Unsupported file format: {file_path.suffix}")
        
        return cls(**data)
    
    def to_file(self, file_path: Union[str, Path]) -> None:
        """Save configuration to file."""
        import yaml
        import json
        
        file_path = Path(file_path)
        
        if file_path.suffix.lower() in [".yml", ".yaml"]:
            with open(file_path, "w", encoding="utf-8") as f:
                yaml.dump(self.dict(), f, default_flow_style=False, indent=2)
        elif file_path.suffix.lower() == ".json":
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(self.dict(), f, indent=2)
        else:
            raise ValueError(f"Unsupported file format: {file_path.suffix}")
    
    @classmethod
    def from_env(cls) -> "Configuration":
        """Load configuration from environment variables."""
        import os
        from dotenv import load_dotenv
        
        load_dotenv()
        
        data = {
            "database": {
                "type": os.getenv("DB_TYPE", "sqlite"),
                "host": os.getenv("DB_HOST", "localhost"),
                "port": int(os.getenv("DB_PORT", "5432")) if os.getenv("DB_PORT") else None,
                "database": os.getenv("DB_NAME", "excel_data"),
                "username": os.getenv("DB_USER"),
                "password": os.getenv("DB_PASSWORD"),
            },
            "excel": {
                "default_sheet": os.getenv("EXCEL_DEFAULT_SHEET"),
                "skip_rows": int(os.getenv("EXCEL_SKIP_ROWS", "0")),
                "header_row": int(os.getenv("EXCEL_HEADER_ROW", "0")),
                "max_rows": int(os.getenv("EXCEL_MAX_ROWS")) if os.getenv("EXCEL_MAX_ROWS") else None,
            },
            "batch_size": int(os.getenv("BATCH_SIZE", "1000")),
            "create_indexes": os.getenv("CREATE_INDEXES", "true").lower() == "true",
            "create_constraints": os.getenv("CREATE_CONSTRAINTS", "true").lower() == "true",
        }
        
        return cls(**data)