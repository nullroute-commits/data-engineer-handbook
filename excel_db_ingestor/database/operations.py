"""Database operations for the Excel-DB Ingestor application."""

import logging
from typing import List, Dict, Any, Optional
from sqlalchemy import text, insert
from sqlalchemy.exc import SQLAlchemyError
from .connection import DatabaseConnection

logger = logging.getLogger(__name__)


class DatabaseOperations:
    """Handles database operations like data insertion and queries."""
    
    def __init__(self, db_connection: DatabaseConnection):
        """Initialize database operations."""
        self.db_connection = db_connection
    
    def insert_data(self, table_name: str, data: List[Dict[str, Any]], batch_size: int = 1000) -> int:
        """Insert data into table in batches."""
        if not data:
            return 0
        
        total_inserted = 0
        
        try:
            with self.db_connection.get_session() as session:
                # Process data in batches
                for i in range(0, len(data), batch_size):
                    batch = data[i:i + batch_size]
                    
                    # Build INSERT statement
                    if self.db_connection.config.type.value == 'sqlite':
                        # SQLite doesn't support INSERT with multiple VALUES
                        for row in batch:
                            self._insert_single_row_sqlite(session, table_name, row)
                            total_inserted += 1
                    else:
                        # Use bulk insert for other databases
                        inserted = self._insert_batch(session, table_name, batch)
                        total_inserted += inserted
                    
                    logger.debug(f"Inserted batch {i//batch_size + 1}: {len(batch)} rows")
            
            logger.info(f"Successfully inserted {total_inserted} rows into table '{table_name}'")
            return total_inserted
            
        except Exception as e:
            logger.error(f"Failed to insert data into table '{table_name}': {str(e)}")
            raise
    
    def _insert_single_row_sqlite(self, session, table_name: str, row: Dict[str, Any]) -> None:
        """Insert single row for SQLite compatibility."""
        columns = list(row.keys())
        values = list(row.values())
        
        # Build INSERT statement
        placeholders = ', '.join(['?' for _ in values])
        column_list = ', '.join(columns)
        
        query = f"INSERT INTO {table_name} ({column_list}) VALUES ({placeholders})"
        
        session.execute(text(query), values)
    
    def _insert_batch(self, session, table_name: str, batch: List[Dict[str, Any]]) -> int:
        """Insert batch of rows using bulk insert."""
        if not batch:
            return 0
        
        # Get column names from first row
        columns = list(batch[0].keys())
        
        # Build INSERT statement
        placeholders = ', '.join([':' + col for col in columns])
        column_list = ', '.join(columns)
        
        query = f"INSERT INTO {table_name} ({column_list}) VALUES ({placeholders})"
        
        # Execute batch insert
        for row in batch:
            session.execute(text(query), row)
        
        return len(batch)
    
    def query_data(self, table_name: str, columns: Optional[List[str]] = None, 
                   where_clause: Optional[str] = None, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Query data from table."""
        try:
            # Build SELECT statement
            if columns:
                column_list = ', '.join(columns)
            else:
                column_list = '*'
            
            query = f"SELECT {column_list} FROM {table_name}"
            
            if where_clause:
                query += f" WHERE {where_clause}"
            
            if limit:
                query += f" LIMIT {limit}"
            
            # Execute query
            result = self.db_connection.execute_query(query)
            
            # Convert to list of dictionaries
            if hasattr(result, 'fetchall'):
                rows = result.fetchall()
                if rows:
                    column_names = [desc[0] for desc in result.description]
                    return [dict(zip(column_names, row)) for row in rows]
            
            return []
            
        except Exception as e:
            logger.error(f"Failed to query table '{table_name}': {str(e)}")
            raise
    
    def count_rows(self, table_name: str, where_clause: Optional[str] = None) -> int:
        """Count rows in table."""
        try:
            query = f"SELECT COUNT(*) FROM {table_name}"
            
            if where_clause:
                query += f" WHERE {where_clause}"
            
            result = self.db_connection.execute_query(query)
            
            if hasattr(result, 'fetchone'):
                count = result.fetchone()
                return count[0] if count else 0
            
            return 0
            
        except Exception as e:
            logger.error(f"Failed to count rows in table '{table_name}': {str(e)}")
            raise
    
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
    
    def get_table_info(self, table_name: str) -> Dict[str, Any]:
        """Get table information and metadata."""
        try:
            info = {
                "name": table_name,
                "exists": self.table_exists(table_name),
                "row_count": 0,
                "column_count": 0,
                "columns": []
            }
            
            if not info["exists"]:
                return info
            
            # Get row count
            info["row_count"] = self.count_rows(table_name)
            
            # Get column information
            if self.db_connection.config.type.value == 'sqlite':
                query = f"PRAGMA table_info({table_name})"
            elif self.db_connection.config.type.value == 'postgresql':
                query = """
                    SELECT column_name, data_type, is_nullable, column_default
                    FROM information_schema.columns 
                    WHERE table_name = :table_name
                    ORDER BY ordinal_position
                """
            elif self.db_connection.config.type.value == 'mysql':
                query = """
                    SELECT column_name, data_type, is_nullable, column_default
                    FROM information_schema.columns 
                    WHERE table_name = :table_name
                    ORDER BY ordinal_position
                """
            else:
                return info
            
            result = self.db_connection.execute_query(query, {"table_name": table_name})
            
            if hasattr(result, 'fetchall'):
                rows = result.fetchall()
                info["column_count"] = len(rows)
                
                if self.db_connection.config.type.value == 'sqlite':
                    for row in rows:
                        info["columns"].append({
                            "name": row[1],
                            "type": row[2],
                            "nullable": not row[3],
                            "default": row[4]
                        })
                else:
                    for row in rows:
                        info["columns"].append({
                            "name": row[0],
                            "type": row[1],
                            "nullable": row[2] == 'YES',
                            "default": row[3]
                        })
            
            return info
            
        except Exception as e:
            logger.error(f"Failed to get table info for '{table_name}': {str(e)}")
            return {"name": table_name, "exists": False, "error": str(e)}
    
    def truncate_table(self, table_name: str) -> bool:
        """Truncate table (remove all data)."""
        try:
            if self.db_connection.config.type.value == 'sqlite':
                query = f"DELETE FROM {table_name}"
            else:
                query = f"TRUNCATE TABLE {table_name}"
            
            self.db_connection.execute_query(query)
            logger.info(f"Successfully truncated table '{table_name}'")
            return True
            
        except Exception as e:
            logger.error(f"Failed to truncate table '{table_name}': {str(e)}")
            raise
    
    def drop_table(self, table_name: str) -> bool:
        """Drop table."""
        try:
            query = f"DROP TABLE IF EXISTS {table_name}"
            self.db_connection.execute_query(query)
            logger.info(f"Successfully dropped table '{table_name}'")
            return True
            
        except Exception as e:
            logger.error(f"Failed to drop table '{table_name}': {str(e)}")
            raise