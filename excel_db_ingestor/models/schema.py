"""Database schema models for the Excel-DB Ingestor application."""

from typing import Dict, List, Optional, Union, Any
from pydantic import BaseModel, Field, validator, model_validator
from enum import Enum


class DataType(str, Enum):
    """Supported database data types."""
    # String types
    VARCHAR = "VARCHAR"
    CHAR = "CHAR"
    TEXT = "TEXT"
    LONGTEXT = "LONGTEXT"
    
    # Numeric types
    INTEGER = "INTEGER"
    BIGINT = "BIGINT"
    SMALLINT = "SMALLINT"
    TINYINT = "TINYINT"
    DECIMAL = "DECIMAL"
    NUMERIC = "NUMERIC"
    FLOAT = "FLOAT"
    DOUBLE = "DOUBLE"
    REAL = "REAL"
    
    # Date/Time types
    DATE = "DATE"
    TIME = "TIME"
    DATETIME = "DATETIME"
    TIMESTAMP = "TIMESTAMP"
    YEAR = "YEAR"
    
    # Boolean types
    BOOLEAN = "BOOLEAN"
    BOOL = "BOOL"
    
    # Binary types
    BLOB = "BLOB"
    LONGBLOB = "LONGBLOB"
    VARBINARY = "VARBINARY"
    
    # JSON type
    JSON = "JSON"


class FilterCondition(str, Enum):
    """Supported filter conditions."""
    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    STARTS_WITH = "starts_with"
    ENDS_WITH = "ends_with"
    GREATER_THAN = "greater_than"
    GREATER_THAN_EQUAL = "greater_than_equal"
    LESS_THAN = "less_than"
    LESS_THAN_EQUAL = "less_than_equal"
    BETWEEN = "between"
    IN = "in"
    NOT_IN = "not_in"
    IS_NULL = "is_null"
    IS_NOT_NULL = "is_not_null"
    REGEX_MATCH = "regex_match"
    REGEX_NOT_MATCH = "regex_not_match"


class ColumnSchema(BaseModel):
    """Database column schema definition."""
    name: str
    data_type: DataType
    nullable: bool = True
    primary_key: bool = False
    unique: bool = False
    auto_increment: bool = False
    default_value: Optional[Union[str, int, float, bool]] = None
    length: Optional[int] = None
    precision: Optional[int] = None
    scale: Optional[int] = None
    comment: Optional[str] = None
    
    @validator("length", "precision", "scale")
    def validate_numeric_constraints(cls, v, values):
        """Validate numeric constraints based on data type."""
        if v is not None and v <= 0:
            raise ValueError("Length, precision, and scale must be positive integers")
        return v
    
    @model_validator(mode='after')
    def validate_data_type_constraints(self):
        """Validate data type specific constraints after all fields are set."""
        if self.data_type in [DataType.VARCHAR, DataType.CHAR] and not self.length:
            raise ValueError(f"{self.data_type.value} requires a length constraint")
        if self.data_type == DataType.DECIMAL and (not self.precision or not self.scale):
            raise ValueError("DECIMAL requires both precision and scale")
        return self
    
    def get_sql_definition(self) -> str:
        """Generate SQL column definition."""
        definition = f"{self.name} {self.data_type.value}"
        
        if self.data_type in [DataType.VARCHAR, DataType.CHAR]:
            if self.length:
                definition += f"({self.length})"
        elif self.data_type == DataType.DECIMAL:
            if self.precision and self.scale:
                definition += f"({self.precision},{self.scale})"
        
        if not self.nullable:
            definition += " NOT NULL"
        
        if self.primary_key:
            definition += " PRIMARY KEY"
        
        if self.unique:
            definition += " UNIQUE"
        
        if self.auto_increment:
            definition += " AUTO_INCREMENT"
        
        if self.default_value is not None:
            if isinstance(self.default_value, str):
                definition += f" DEFAULT '{self.default_value}'"
            else:
                definition += f" DEFAULT {self.default_value}"
        
        if self.comment:
            definition += f" COMMENT '{self.comment}'"
        
        return definition


class IndexSchema(BaseModel):
    """Database index schema definition."""
    name: str
    columns: List[str]
    unique: bool = False
    type: Optional[str] = None  # BTREE, HASH, etc.
    comment: Optional[str] = None


class ConstraintSchema(BaseModel):
    """Database constraint schema definition."""
    name: str
    type: str  # PRIMARY_KEY, FOREIGN_KEY, CHECK, UNIQUE, NOT_NULL
    columns: List[str]
    reference_table: Optional[str] = None
    reference_columns: Optional[List[str]] = None
    check_condition: Optional[str] = None
    on_delete: Optional[str] = None  # CASCADE, SET_NULL, etc.
    on_update: Optional[str] = None


class TableSchema(BaseModel):
    """Database table schema definition."""
    name: str
    columns: List[ColumnSchema]
    indexes: Optional[List[IndexSchema]] = None
    constraints: Optional[List[ConstraintSchema]] = None
    comment: Optional[str] = None
    engine: Optional[str] = None  # InnoDB, MyISAM, etc.
    charset: Optional[str] = None
    collation: Optional[str] = None
    
    @validator("columns")
    def validate_columns(cls, v):
        """Validate table columns."""
        if not v:
            raise ValueError("Table must have at least one column")
        
        # Check for duplicate column names
        column_names = [col.name for col in v]
        if len(column_names) != len(set(column_names)):
            raise ValueError("Duplicate column names are not allowed")
        
        # Check for primary key
        primary_keys = [col for col in v if col.primary_key]
        if len(primary_keys) > 1:
            raise ValueError("Table can have only one primary key")
        
        return v
    
    def get_column_by_name(self, name: str) -> Optional[ColumnSchema]:
        """Get column schema by name."""
        for column in self.columns:
            if column.name.lower() == name.lower():
                return column
        return None
    
    def get_primary_key_column(self) -> Optional[ColumnSchema]:
        """Get primary key column if exists."""
        for column in self.columns:
            if column.primary_key:
                return column
        return None
    
    def get_sql_create_table(self) -> str:
        """Generate SQL CREATE TABLE statement."""
        sql = f"CREATE TABLE {self.name} (\n"
        
        # Add columns
        column_definitions = []
        for column in self.columns:
            column_definitions.append(f"  {column.get_sql_definition()}")
        
        # Add constraints
        if self.constraints:
            for constraint in self.constraints:
                if constraint.type == "PRIMARY_KEY":
                    column_definitions.append(f"  PRIMARY KEY ({', '.join(constraint.columns)})")
                elif constraint.type == "UNIQUE":
                    column_definitions.append(f"  UNIQUE KEY {constraint.name} ({', '.join(constraint.columns)})")
                elif constraint.type == "FOREIGN_KEY":
                    fk_def = f"  FOREIGN KEY {constraint.name} ({', '.join(constraint.columns)})"
                    fk_def += f" REFERENCES {constraint.reference_table} ({', '.join(constraint.reference_columns or [])})"
                    if constraint.on_delete:
                        fk_def += f" ON DELETE {constraint.on_delete}"
                    if constraint.on_update:
                        fk_def += f" ON UPDATE {constraint.on_update}"
                    column_definitions.append(fk_def)
                elif constraint.type == "CHECK":
                    column_definitions.append(f"  CHECK {constraint.name} ({constraint.check_condition})")
        
        sql += ",\n".join(column_definitions)
        sql += "\n)"
        
        # Add table options
        if self.engine:
            sql += f" ENGINE={self.engine}"
        if self.charset:
            sql += f" DEFAULT CHARSET={self.charset}"
        if self.collation:
            sql += f" COLLATE={self.collation}"
        if self.comment:
            sql += f" COMMENT='{self.comment}'"
        
        return sql
    
    def get_sql_create_indexes(self) -> List[str]:
        """Generate SQL CREATE INDEX statements."""
        if not self.indexes:
            return []
        
        index_statements = []
        for index in self.indexes:
            sql = "CREATE"
            if index.unique:
                sql += " UNIQUE"
            sql += f" INDEX {index.name} ON {self.name}"
            if index.type:
                sql += f" USING {index.type}"
            sql += f" ({', '.join(index.columns)})"
            if index.comment:
                sql += f" COMMENT '{index.comment}'"
            index_statements.append(sql)
        
        return index_statements
    
    def validate_data(self, data: List[Dict[str, Any]]) -> List[str]:
        """Validate data against schema and return validation errors."""
        errors = []
        
        for row_idx, row in enumerate(data):
            for col_name, value in row.items():
                column = self.get_column_by_name(col_name)
                if not column:
                    errors.append(f"Row {row_idx + 1}: Unknown column '{col_name}'")
                    continue
                
                # Check nullable constraint
                if value is None and not column.nullable:
                    errors.append(f"Row {row_idx + 1}, Column '{col_name}': Cannot be NULL")
                
                # Check data type constraints
                if value is not None:
                    try:
                        self._validate_value_type(column, value)
                    except ValueError as e:
                        errors.append(f"Row {row_idx + 1}, Column '{col_name}': {str(e)}")
        
        return errors
    
    def _validate_value_type(self, column: ColumnSchema, value: Any) -> None:
        """Validate value type against column data type."""
        if column.data_type == DataType.INTEGER:
            if not isinstance(value, (int, float)) or int(value) != value:
                raise ValueError(f"Expected integer, got {type(value).__name__}")
        elif column.data_type == DataType.VARCHAR:
            if not isinstance(value, str):
                raise ValueError(f"Expected string, got {type(value).__name__}")
            if column.length and len(value) > column.length:
                raise ValueError(f"String length {len(value)} exceeds limit {column.length}")
        elif column.data_type == DataType.DECIMAL:
            if not isinstance(value, (int, float)):
                raise ValueError(f"Expected numeric, got {type(value).__name__}")
        # Add more type validations as needed