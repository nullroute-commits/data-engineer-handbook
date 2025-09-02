"""Schema generator for creating database table schemas from Excel sheets."""

from typing import List, Optional
from ..models.schema import TableSchema, ColumnSchema, DataType, IndexSchema, ConstraintSchema
from ..models.excel import ExcelSheet, ExcelColumn
from ..models.config import Configuration


class SchemaGenerator:
    """Generates optimal database schemas from Excel sheets."""
    
    def generate_schema(self, sheet: ExcelSheet, config: Configuration) -> TableSchema:
        """Generate table schema from Excel sheet."""
        # Generate table name
        table_name = self._generate_table_name(sheet, config)
        
        # Generate columns
        columns = self._generate_columns(sheet, config)
        
        # Generate indexes
        indexes = self._generate_indexes(sheet, columns) if config.create_indexes else None
        
        # Generate constraints
        constraints = self._generate_constraints(sheet, columns) if config.create_constraints else None
        
        return TableSchema(
            name=table_name,
            columns=columns,
            indexes=indexes,
            constraints=constraints,
            comment=f"Generated from Excel sheet: {sheet.name}"
        )
    
    def _generate_table_name(self, sheet: ExcelSheet, config: Configuration) -> str:
        """Generate table name from sheet and configuration."""
        if config.output_table:
            return config.output_table
        
        # Clean sheet name for table name
        table_name = sheet.name.lower()
        table_name = ''.join(c for c in table_name if c.isalnum() or c == '_')
        
        # Ensure it starts with a letter
        if table_name and not table_name[0].isalpha():
            table_name = f"table_{table_name}"
        
        # Handle empty names
        if not table_name:
            table_name = "excel_data"
        
        return table_name
    
    def _generate_columns(self, sheet: ExcelSheet, config: Configuration) -> List[ColumnSchema]:
        """Generate column schemas from Excel columns."""
        columns = []
        
        for i, excel_col in enumerate(sheet.columns):
            # Determine data type
            data_type = self._determine_data_type(excel_col, config)
            
            # Determine constraints
            nullable = excel_col.null_count == 0
            primary_key = i == 0 and excel_col.unique_count == sheet.row_count and excel_col.null_count == 0
            unique = excel_col.unique_count == sheet.row_count and excel_col.null_count == 0
            
            # Determine length for string types
            length = None
            if data_type in [DataType.VARCHAR, DataType.CHAR]:
                # Always set a length for VARCHAR/CHAR columns
                if hasattr(excel_col, 'avg_value') and excel_col.avg_value and excel_col.avg_value > 0:
                    length = max(255, int(excel_col.avg_value * 2))  # Double the average for safety, min 255
                else:
                    # Calculate length from sample values if avg_value is not available
                    max_length = 0
                    for value in excel_col.sample_values:
                        if value is not None:
                            max_length = max(max_length, len(str(value)))
                    length = max(255, max_length * 2)  # Double the max length for safety, min 255
                
                # Ensure length is never None for VARCHAR/CHAR columns
                if length is None:
                    length = 255  # Fallback length
            
            # Determine precision and scale for decimal types
            precision = None
            scale = None
            if data_type == DataType.DECIMAL:
                precision = 15
                scale = 6
            
            # Create column schema
            column = ColumnSchema(
                name=excel_col.name,
                data_type=data_type,
                nullable=nullable,
                primary_key=primary_key,
                unique=unique,
                auto_increment=primary_key and data_type == DataType.INTEGER,
                length=length,
                precision=precision,
                scale=scale,
                comment=f"Original Excel type: {excel_col.data_type}"
            )
            
            columns.append(column)
        
        return columns
    
    def _determine_data_type(self, excel_col: ExcelColumn, config: Configuration) -> DataType:
        """Determine optimal database data type for Excel column."""
        # Check if custom data type is specified
        if config.data_types and excel_col.name in config.data_types:
            custom_type = config.data_types[excel_col.name].target_type
            return self._parse_data_type(custom_type)
        
        # Use suggested type from Excel analysis
        if excel_col.suggested_db_type:
            return self._parse_data_type(excel_col.suggested_db_type)
        
        # Infer from Excel data type
        excel_type = excel_col.data_type
        
        if excel_type == 'int64':
            return DataType.INTEGER
        elif excel_type == 'float64':
            return DataType.DECIMAL
        elif excel_type == 'object':
            return DataType.VARCHAR  # Always return VARCHAR for object types, length will be set later
        elif excel_type.startswith('datetime64'):
            return DataType.TIMESTAMP
        elif excel_type == 'bool':
            return DataType.BOOLEAN
        else:
            return DataType.TEXT  # Default fallback
    
    def _parse_data_type(self, type_string: str) -> DataType:
        """Parse data type string to DataType enum."""
        type_string = type_string.upper()
        
        # Handle VARCHAR(length) format
        if type_string.startswith('VARCHAR'):
            return DataType.VARCHAR
        elif type_string.startswith('CHAR'):
            return DataType.CHAR
        elif type_string.startswith('DECIMAL'):
            return DataType.DECIMAL
        
        # Direct mapping
        type_mapping = {
            'INTEGER': DataType.INTEGER,
            'BIGINT': DataType.BIGINT,
            'SMALLINT': DataType.SMALLINT,
            'TINYINT': DataType.TINYINT,
            'FLOAT': DataType.FLOAT,
            'DOUBLE': DataType.DOUBLE,
            'REAL': DataType.REAL,
            'TEXT': DataType.TEXT,
            'LONGTEXT': DataType.LONGTEXT,
            'DATE': DataType.DATE,
            'TIME': DataType.TIME,
            'DATETIME': DataType.DATETIME,
            'TIMESTAMP': DataType.TIMESTAMP,
            'YEAR': DataType.YEAR,
            'BOOLEAN': DataType.BOOLEAN,
            'BOOL': DataType.BOOL,
            'BLOB': DataType.BLOB,
            'LONGBLOB': DataType.LONGBLOB,
            'VARBINARY': DataType.VARBINARY,
            'JSON': DataType.JSON
        }
        
        return type_mapping.get(type_string, DataType.TEXT)
    
    def _generate_indexes(self, sheet: ExcelSheet, columns: List[ColumnSchema]) -> List[IndexSchema]:
        """Generate indexes for optimal query performance."""
        indexes = []
        
        # Primary key index (automatically created by database)
        
        # Unique indexes for unique columns
        for column in columns:
            if column.unique and not column.primary_key:
                indexes.append(IndexSchema(
                    name=f"idx_{column.name}_unique",
                    columns=[column.name],
                    unique=True,
                    comment=f"Unique index on {column.name}"
                ))
        
        # Performance indexes for frequently queried columns
        performance_columns = ['status', 'category', 'type', 'date', 'created_at', 'updated_at']
        for col_name in performance_columns:
            column = next((col for col in columns if col.name.lower() == col_name.lower()), None)
            if column:
                indexes.append(IndexSchema(
                    name=f"idx_{column.name}_perf",
                    columns=[column.name],
                    unique=False,
                    comment=f"Performance index on {column.name}"
                ))
        
        # Composite indexes for common query patterns
        if len(columns) >= 3:
#            status_col = next((col for col in columns if "status" in col.name.lower()), None)
            status_col = next((col for col in columns if 'status' in col.name.lower()), None)
#            date_col = next((col for col in columns if any(word in col.name.lower() for word in ["date", "time", "created", "updated"]), None)
            
            if status_col and date_col:
                indexes.append(IndexSchema(
                    name=f"idx_{status_col.name}_{date_col.name}",
                    columns=[status_col.name, date_col.name],
                    unique=False,
                    comment=f"Composite index on {status_col.name} + {date_col.name}"
                ))
        
        return indexes
    
    def _generate_constraints(self, sheet: ExcelSheet, columns: List[ColumnSchema]) -> List[ConstraintSchema]:
        """Generate constraints for data integrity."""
        constraints = []
        
        # Primary key constraint
        primary_key_cols = [col.name for col in columns if col.primary_key]
        if primary_key_cols:
            constraints.append(ConstraintSchema(
                name=f"pk_{sheet.name.lower()}",
                type="PRIMARY_KEY",
                columns=primary_key_cols
            ))
        
        # Unique constraints
        for column in columns:
            if column.unique and not column.primary_key:
                constraints.append(ConstraintSchema(
                    name=f"uq_{column.name}",
                    type="UNIQUE",
                    columns=[column.name]
                ))
        
        # Check constraints for data validation
        for column in columns:
            if column.data_type == DataType.INTEGER:
                # Check for positive values if it looks like an ID or count
                if any(word in column.name.lower() for word in ['id', 'count', 'number', 'amount']):
                    constraints.append(ConstraintSchema(
                        name=f"chk_{column.name}_positive",
                        type="CHECK",
                        columns=[column.name],
                        check_condition=f"{column.name} >= 0"
                    ))
            
            elif column.data_type == DataType.VARCHAR:
                # Check for non-empty strings if not nullable
                if not column.nullable:
                    constraints.append(ConstraintSchema(
                        name=f"chk_{column.name}_not_empty",
                        type="CHECK",
                        columns=[column.name],
                        check_condition=f"LENGTH({column.name}) > 0"
                    ))
        
        return constraints
    
    def optimize_schema(self, schema: TableSchema, usage_patterns: Optional[List[str]] = None) -> TableSchema:
        """Optimize schema based on usage patterns."""
        # This method could be enhanced with machine learning or usage analytics
        # For now, we'll apply some basic optimizations
        
        optimized_columns = []
        
        for column in schema.columns:
            # Optimize VARCHAR lengths based on actual data
            if column.data_type == DataType.VARCHAR and column.length:
                # Reduce length if it's unnecessarily large
                if column.length > 1000:
                    column.length = 1000
                elif column.length > 500:
                    column.length = 500
            
            # Optimize numeric types
            elif column.data_type == DataType.INTEGER:
                # Use smaller integer types if possible
                pass  # Could add logic to determine optimal integer size
            
            optimized_columns.append(column)
        
        return TableSchema(
            name=schema.name,
            columns=optimized_columns,
            indexes=schema.indexes,
            constraints=schema.constraints,
            comment=schema.comment
        )