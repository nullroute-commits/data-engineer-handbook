"""Database connection management for the Excel-DB Ingestor application."""

from typing import Optional, Dict, Any
from contextlib import contextmanager
import logging
from sqlalchemy import create_engine, Engine, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError
from ..models.config import DatabaseConfig, DatabaseType

logger = logging.getLogger(__name__)


class DatabaseConnection:
    """Database connection wrapper with connection pooling and management."""
    
    def __init__(self, config: DatabaseConfig):
        """Initialize database connection."""
        self.config = config
        self.engine: Optional[Engine] = None
        self.session_factory: Optional[sessionmaker] = None
        self._connection_pool_size = 10
        self._max_overflow = 20
        self._pool_timeout = 30
        self._pool_recycle = 3600
        
    def connect(self) -> None:
        """Establish database connection."""
        try:
            connection_string = self._build_connection_string()
            
            # Configure connection pool
            pool_config = {
                "pool_size": self._connection_pool_size,
                "max_overflow": self._max_overflow,
                "pool_timeout": self._pool_timeout,
                "pool_recycle": self._pool_recycle,
                "echo": False,  # Set to True for SQL debugging
            }
            
            # Database-specific configurations
            if self.config.type == DatabaseType.POSTGRESQL:
                pool_config.update({
                    "pool_pre_ping": True,
                    "pool_use_lifo": True,
                })
            elif self.config.type == DatabaseType.MYSQL:
                pool_config.update({
                    "pool_pre_ping": True,
                    "charset": "utf8mb4",
                })
            elif self.config.type == DatabaseType.SQLITE:
                pool_config.update({
                    "poolclass": None,  # SQLite doesn't support connection pooling
                })
            
            self.engine = create_engine(connection_string, **pool_config)
            self.session_factory = sessionmaker(bind=self.engine)
            
            # Test connection
            self._test_connection()
            
            logger.info(f"Successfully connected to {self.config.type.value} database: {self.config.database}")
            
        except Exception as e:
            logger.error(f"Failed to connect to database: {str(e)}")
            raise
    
    def _build_connection_string(self) -> str:
        """Build database connection string."""
        if self.config.connection_string:
            return self.config.connection_string
        
        if self.config.type == DatabaseType.SQLITE:
            return f"sqlite:///{self.config.database}"
        
        # Build connection string for PostgreSQL/MySQL
        if self.config.username and self.config.password:
            auth = f"{self.config.username}:{self.config.password}"
        elif self.config.username:
            auth = self.config.username
        else:
            auth = ""
        
        host_port = f"{self.config.host}:{self.config.port}"
        
        if auth:
            return f"{self.config.type.value}://{auth}@{host_port}/{self.config.database}"
        else:
            return f"{self.config.type.value}://{host_port}/{self.config.database}"
    
    def _test_connection(self) -> None:
        """Test database connection."""
        if not self.engine:
            raise RuntimeError("Engine not initialized")
        
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
        except SQLAlchemyError as e:
            raise ConnectionError(f"Database connection test failed: {str(e)}")
    
    def disconnect(self) -> None:
        """Close database connection and dispose engine."""
        if self.engine:
            self.engine.dispose()
            self.engine = None
            self.session_factory = None
            logger.info("Database connection closed")
    
    @contextmanager
    def get_session(self):
        """Get database session with automatic cleanup."""
        if not self.session_factory:
            raise RuntimeError("Database not connected")
        
        session = self.session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    def execute_query(self, query: str, params: Optional[Dict[str, Any]] = None) -> Any:
        """Execute a raw SQL query."""
        if not self.engine:
            raise RuntimeError("Database not connected")
        
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(query), params or {})
                return result
        except SQLAlchemyError as e:
            logger.error(f"Query execution failed: {str(e)}")
            raise
    
    def get_database_info(self) -> Dict[str, Any]:
        """Get database information and metadata."""
        if not self.engine:
            raise RuntimeError("Database not connected")
        
        info = {
            "type": self.config.type.value,
            "database": self.config.database,
            "host": self.config.host,
            "port": self.config.port,
            "username": self.config.username,
            "pool_size": self._connection_pool_size,
            "max_overflow": self._max_overflow,
        }
        
        # Get database version
        try:
            if self.config.type == DatabaseType.POSTGRESQL:
                result = self.execute_query("SELECT version()")
                info["version"] = result.fetchone()[0]
            elif self.config.type == DatabaseType.MYSQL:
                result = self.execute_query("SELECT VERSION()")
                info["version"] = result.fetchone()[0]
            elif self.config.type == DatabaseType.SQLITE:
                result = self.execute_query("SELECT sqlite_version()")
                info["version"] = result.fetchone()[0]
        except Exception as e:
            logger.warning(f"Could not retrieve database version: {str(e)}")
            info["version"] = "Unknown"
        
        return info
    
    def is_connected(self) -> bool:
        """Check if database is connected."""
        return self.engine is not None and self.session_factory is not None
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()


class ConnectionFactory:
    """Factory for creating database connections."""
    
    _connections: Dict[str, DatabaseConnection] = {}
    
    @classmethod
    def create_connection(cls, config: DatabaseConfig) -> DatabaseConnection:
        """Create or get existing database connection."""
        connection_key = f"{config.type.value}_{config.host}_{config.port}_{config.database}"
        
        if connection_key not in cls._connections:
            cls._connections[connection_key] = DatabaseConnection(config)
        
        return cls._connections[connection_key]
    
    @classmethod
    def close_all_connections(cls) -> None:
        """Close all database connections."""
        for connection in cls._connections.values():
            try:
                connection.disconnect()
            except Exception as e:
                logger.error(f"Error closing connection: {str(e)}")
        
        cls._connections.clear()
    
    @classmethod
    def get_connection_info(cls) -> Dict[str, Dict[str, Any]]:
        """Get information about all connections."""
        info = {}
        for key, connection in cls._connections.items():
            if connection.is_connected():
                info[key] = connection.get_database_info()
            else:
                info[key] = {"status": "disconnected"}
        return info