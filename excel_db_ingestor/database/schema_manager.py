"""Schema manager for creating and managing database schemas."""

import logging
from typing import List, Optional
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from .connection import DatabaseConnection
from ..models.schema import TableSchema, ColumnSchema, IndexSchema, ConstraintSchema

logger = logging.getLogger(__name__)


class SchemaManager:
    """Manages database schemas, tables, indexes, and constraints."""
    
    def __init__(self, db_connection: DatabaseConnection):
        """Initialize schema manager."""
        self.db_connection = db_connection
    
    def create_table(self, table_schema: TableSchema) -> bool:
        """Create table from schema."""
        try:
            # Generate CREATE TABLE SQL
            create_sql = table_schema.get_sql_create_table()
            
            # Execute CREATE TABLE
            self.db_connection.execute_query(create_sql)
            
            logger.info(f"Successfully created table '{table_schema.name}'")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create table '{table_schema.name}': {str(e)}")
            raise
    
    def drop_table(self, table_name: str) -> bool:
        """Drop table."""
        try:
            # Drop dependent objects first
            self._drop_dependent_objects(table_name)
            
            # Drop table
            drop_sql = f"DROP TABLE IF EXISTS {table_name}"
            self.db_connection.execute_query(drop_sql)
            
            logger.info(f"Successfully dropped table '{table_name}'")
            return True
            
        except Exception as e:
            logger.error(f"Failed to drop table '{table_name}': {str(e)}")
            raise
    
    def _drop_dependent_objects(self, table_name: str) -> None:
        """Drop indexes and constraints before dropping table."""
        try:
            # Drop indexes
            if self.db_connection.config.type.value == 'postgresql':
                # Get index names
                index_query = """
                    SELECT indexname FROM pg_indexes 
                    WHERE tablename = :table_name
                """
                result = self.db_connection.execute_query(index_query, {"table_name": table_name})
                
                if hasattr(result, 'fetchall'):
                    for row in result.fetchall():
                        index_name = row[0]
                        if not index_name.endswith('_pkey'):  # Don't drop primary key indexes
                            drop_index_sql = f"DROP INDEX IF EXISTS {index_name}"
                            self.db_connection.execute_query(drop_index_sql)
            
            elif self.db_connection.config.type.value == 'mysql':
                # MySQL automatically drops indexes when table is dropped
                pass
            
            elif self.db_connection.config.type.value == 'sqlite':
                # SQLite automatically drops indexes when table is dropped
                pass
                
        except Exception as e:
            logger.warning(f"Failed to drop dependent objects for table '{table_name}': {str(e)}")
    
    def table_exists(self, table_name: str) -> bool:
        """Check if table exists."""
        try:
            if self.db_connection.config.type.value == 'sqlite':
                query = "SELECT name FROM sqlite_master WHERE type='table' AND name=:table_name"
            elif self.db_connection.config.type.value == 'postgresql':
                query = "SELECT table_name FROM information_schema.tables WHERE table_name = :table_name"
            elif self.db_connection.config.type.value == 'mysql':
                query = "SELECT table_name FROM information_schema.tables WHERE table_name = :table_name"
            else:
                return False
            
            result = self.db_connection.execute_query(query, {"table_name": table_name})
            
            if hasattr(result, 'fetchone'):
                return result.fetchone() is not None
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to check if table '{table_name}' exists: {str(e)}")
            return False
    
    def create_index(self, table_name: str, index_schema: IndexSchema) -> bool:
        """Create index on table."""
        try:
            # Generate CREATE INDEX SQL
            create_index_sql = self._generate_create_index_sql(table_name, index_schema)
            
            # Execute CREATE INDEX
            self.db_connection.execute_query(create_index_sql)
            
            logger.info(f"Successfully created index '{index_schema.name}' on table '{table_name}'")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create index '{index_schema.name}' on table '{table_name}': {str(e)}")
            raise
    
    def _generate_create_index_sql(self, table_name: str, index_schema: IndexSchema) -> str:
        """Generate CREATE INDEX SQL statement."""
        sql = "CREATE"
        
        if index_schema.unique:
            sql += " UNIQUE"
        
        sql += f" INDEX {index_schema.name} ON {table_name}"
        
        if index_schema.type:
            sql += f" USING {index_schema.type}"
        
        sql += f" ({', '.join(index_schema.columns)})"
        
        if index_schema.comment:
            if self.db_connection.config.type.value == 'mysql':
                sql += f" COMMENT '{index_schema.comment}'"
        
        return sql
    
    def create_constraint(self, table_name: str, constraint_schema: ConstraintSchema) -> bool:
        """Create constraint on table."""
        try:
            # Generate ALTER TABLE SQL
            alter_sql = self._generate_alter_table_sql(table_name, constraint_schema)
            
            # Execute ALTER TABLE
            self.db_connection.execute_query(alter_sql)
            
            logger.info(f"Successfully created constraint '{constraint_schema.name}' on table '{table_name}'")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create constraint '{constraint_schema.name}' on table '{table_name}': {str(e)}")
            raise
    
    def _generate_alter_table_sql(self, table_name: str, constraint_schema: ConstraintSchema) -> str:
        """Generate ALTER TABLE SQL statement."""
        sql = f"ALTER TABLE {table_name} ADD"
        
        if constraint_schema.type == "PRIMARY_KEY":
            sql += f" PRIMARY KEY ({', '.join(constraint_schema.columns)})"
        
        elif constraint_schema.type == "UNIQUE":
            sql += f" CONSTRAINT {constraint_schema.name} UNIQUE ({', '.join(constraint_schema.columns)})"
        
        elif constraint_schema.type == "FOREIGN_KEY":
            sql += f" CONSTRAINT {constraint_schema.name} FOREIGN KEY ({', '.join(constraint_schema.columns)})"
            sql += f" REFERENCES {constraint_schema.reference_table} ({', '.join(constraint_schema.reference_columns or [])})"
            
            if constraint_schema.on_delete:
                sql += f" ON DELETE {constraint_schema.on_delete}"
            if constraint_schema.on_update:
                sql += f" ON UPDATE {constraint_schema.on_update}"
        
        elif constraint_schema.type == "CHECK":
            sql += f" CONSTRAINT {constraint_schema.name} CHECK ({constraint_schema.check_condition})"
        
        return sql
    
    def get_table_schema(self, table_name: str) -> Optional[TableSchema]:
        """Get table schema from database."""
        try:
            if not self.table_exists(table_name):
                return None
            
            # Get column information
            columns = self._get_table_columns(table_name)
            
            # Get index information
            indexes = self._get_table_indexes(table_name)
            
            # Get constraint information
            constraints = self._get_table_constraints(table_name)
            
            return TableSchema(
                name=table_name,
                columns=columns,
                indexes=indexes,
                constraints=constraints
            )
            
        except Exception as e:
            logger.error(f"Failed to get table schema for '{table_name}': {str(e)}")
            return None
    
    def _get_table_columns(self, table_name: str) -> List[ColumnSchema]:
        """Get column information from database."""
        columns = []
        
        try:
            if self.db_connection.config.type.value == 'sqlite':
                query = f"PRAGMA table_info({table_name})"
                result = self.db_connection.execute_query(query)
                
                if hasattr(result, 'fetchall'):
                    for row in result.fetchall():
                        column = ColumnSchema(
                            name=row[1],
                            data_type=self._map_sqlite_type(row[2]),
                            nullable=not row[3],
                            primary_key=bool(row[5])
                        )
                        columns.append(column)
            
            elif self.db_connection.config.type.value == 'postgresql':
                query = """
                    SELECT column_name, data_type, is_nullable, column_default,
                           CASE WHEN pk.column_name IS NOT NULL THEN true ELSE false END as is_primary_key
                    FROM information_schema.columns c
                    LEFT JOIN (
                        SELECT kcu.column_name
                        FROM information_schema.table_constraints tc
                        JOIN information_schema.key_column_usage kcu ON tc.constraint_name = kcu.constraint_name
                        WHERE tc.table_name = :table_name AND tc.constraint_type = 'PRIMARY KEY'
                    ) pk ON c.column_name = pk.column_name
                    WHERE c.table_name = :table_name
                    ORDER BY c.ordinal_position
                """
                result = self.db_connection.execute_query(query, {"table_name": table_name})
                
                if hasattr(result, 'fetchall'):
                    for row in result.fetchall():
                        column = ColumnSchema(
                            name=row[0],
                            data_type=self._map_postgresql_type(row[1]),
                            nullable=row[2] == 'YES',
                            primary_key=row[4]
                        )
                        columns.append(column)
            
            elif self.db_connection.config.type.value == 'mysql':
                query = """
                    SELECT column_name, data_type, is_nullable, column_default,
                           CASE WHEN pk.column_name IS NOT NULL THEN true ELSE false END as is_primary_key
                    FROM information_schema.columns c
                    LEFT JOIN (
                        SELECT kcu.column_name
                        FROM information_schema.table_constraints tc
                        JOIN information_schema.key_column_usage kcu ON tc.constraint_name = kcu.constraint_name
                        WHERE tc.table_name = :table_name AND tc.constraint_type = 'PRIMARY KEY'
                    ) pk ON c.column_name = pk.column_name
                    WHERE c.table_name = :table_name
                    ORDER BY c.ordinal_position
                """
                result = self.db_connection.execute_query(query, {"table_name": table_name})
                
                if hasattr(result, 'fetchall'):
                    for row in result.fetchall():
                        column = ColumnSchema(
                            name=row[0],
                            data_type=self._map_mysql_type(row[1]),
                            nullable=row[2] == 'YES',
                            primary_key=row[4]
                        )
                        columns.append(column)
        
        except Exception as e:
            logger.error(f"Failed to get columns for table '{table_name}': {str(e)}")
        
        return columns
    
    def _get_table_indexes(self, table_name: str) -> List[IndexSchema]:
        """Get index information from database."""
        indexes = []
        
        try:
            if self.db_connection.config.type.value == 'sqlite':
                query = f"PRAGMA index_list({table_name})"
                result = self.db_connection.execute_query(query)
                
                if hasattr(result, 'fetchall'):
                    for row in result.fetchall():
                        index_name = row[1]
                        is_unique = bool(row[2])
                        
                        # Get index columns
                        index_info_query = f"PRAGMA index_info({index_name})"
                        index_info_result = self.db_connection.execute_query(index_info_query)
                        
                        if hasattr(index_info_result, 'fetchall'):
                            index_columns = []
                            for col_row in index_info_result.fetchall():
                                col_name_query = f"PRAGMA table_info({table_name})"
                                col_result = self.db_connection.execute_query(col_name_query)
                                if hasattr(col_result, 'fetchall'):
                                    col_info = col_result.fetchall()[col_row[1]]
                                    index_columns.append(col_info[1])
                            
                            index = IndexSchema(
                                name=index_name,
                                columns=index_columns,
                                unique=is_unique
                            )
                            indexes.append(index)
            
            # Add similar logic for PostgreSQL and MySQL
            # This is a simplified version - full implementation would be more complex
        
        except Exception as e:
            logger.error(f"Failed to get indexes for table '{table_name}': {str(e)}")
        
        return indexes
    
    def _get_table_constraints(self, table_name: str) -> List[ConstraintSchema]:
        """Get constraint information from database."""
        # This would be implemented similarly to _get_table_indexes
        # For now, return empty list
        return []
    
    def _map_sqlite_type(self, sqlite_type: str):
        """Map SQLite data type to our DataType enum."""
        from ..models.schema import DataType
        
        type_mapping = {
            'INTEGER': DataType.INTEGER,
            'REAL': DataType.REAL,
            'TEXT': DataType.TEXT,
            'BLOB': DataType.BLOB,
            'NUMERIC': DataType.DECIMAL
        }
        
        return type_mapping.get(sqlite_type.upper(), DataType.TEXT)
    
    def _map_postgresql_type(self, pg_type: str):
        """Map PostgreSQL data type to our DataType enum."""
        from ..models.schema import DataType
        
        type_mapping = {
            'integer': DataType.INTEGER,
            'bigint': DataType.BIGINT,
            'smallint': DataType.SMALLINT,
            'numeric': DataType.DECIMAL,
            'character varying': DataType.VARCHAR,
            'character': DataType.CHAR,
            'text': DataType.TEXT,
            'timestamp without time zone': DataType.TIMESTAMP,
            'date': DataType.DATE,
            'boolean': DataType.BOOLEAN
        }
        
        return type_mapping.get(pg_type.lower(), DataType.TEXT)
    
    def _map_mysql_type(self, mysql_type: str):
        """Map MySQL data type to our DataType enum."""
        from ..models.schema import DataType
        
        type_mapping = {
            'int': DataType.INTEGER,
            'bigint': DataType.BIGINT,
            'smallint': DataType.SMALLINT,
            'tinyint': DataType.TINYINT,
            'decimal': DataType.DECIMAL,
            'varchar': DataType.VARCHAR,
            'char': DataType.CHAR,
            'text': DataType.TEXT,
            'longtext': DataType.LONGTEXT,
            'datetime': DataType.DATETIME,
            'timestamp': DataType.TIMESTAMP,
            'date': DataType.DATE,
            'bool': DataType.BOOLEAN
        }
        
        return type_mapping.get(mysql_type.lower(), DataType.TEXT)