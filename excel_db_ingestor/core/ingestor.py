"""Main Excel-DB Ingestor class that orchestrates the ingestion process."""

import logging
from typing import Dict, List, Optional, Union, Any
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from ..models.config import Configuration
from ..models.schema import TableSchema, ColumnSchema, DataType
from ..models.excel import ExcelWorkbook, ExcelSheet
from ..excel.processor import ExcelProcessor
from ..database.connection import DatabaseConnection, ConnectionFactory
from ..database.operations import DatabaseOperations
from ..database.schema_manager import SchemaManager
from .data_processor import DataProcessor
from .schema_generator import SchemaGenerator

logger = logging.getLogger(__name__)
console = Console()


class ExcelDBIngestor:
    """Main class for ingesting Excel workbooks into databases."""
    
    def __init__(self, config: Configuration):
        """Initialize the Excel-DB Ingestor."""
        self.config = config
        self.excel_processor = ExcelProcessor(config.excel)
        self.db_connection = ConnectionFactory.create_connection(config.database)
        self.db_operations = DatabaseOperations(self.db_connection)
        self.schema_manager = SchemaManager(self.db_connection)
        self.data_processor = DataProcessor(config)
        self.schema_generator = SchemaGenerator()
        
        # Processing state
        self.current_workbook: Optional[ExcelWorkbook] = None
        self.current_sheet: Optional[ExcelSheet] = None
        self.processed_rows = 0
        self.total_rows = 0
        self.errors: List[str] = []
        self.warnings: List[str] = []
    
    def ingest_workbook(self, file_path: Union[str, Path], sheet_name: Optional[str] = None) -> bool:
        """Ingest Excel workbook into database."""
        try:
            console.print(f"\n🚀 [bold blue]Starting Excel workbook ingestion[/bold blue]")
            console.print(f"📁 File: {file_path}")
            
            # Load and validate workbook
            self._load_workbook(file_path)
            
            # Process sheets
            if sheet_name:
                sheets_to_process = [self.current_workbook.get_sheet_by_name(sheet_name)]
                if not sheets_to_process[0]:
                    raise ValueError(f"Sheet '{sheet_name}' not found in workbook")
            else:
                sheets_to_process = self.current_workbook.sheets
            
            # Process each sheet
            for sheet in sheets_to_process:
                if sheet:
                    self._process_sheet(sheet)
            
            # Final summary
            self._print_summary()
            
            return len(self.errors) == 0
            
        except Exception as e:
            logger.error(f"Ingestion failed: {str(e)}")
            console.print(f"\n❌ [bold red]Ingestion failed: {str(e)}[/bold red]")
            return False
    
    def _load_workbook(self, file_path: Union[str, Path]) -> None:
        """Load and validate Excel workbook."""
        console.print("\n📊 [yellow]Loading Excel workbook...[/yellow]")
        
        # Validate file
        is_valid, errors = self.excel_processor.validate_file(file_path)
        if not is_valid:
            error_msg = "\n".join(errors)
            raise ValueError(f"Excel file validation failed:\n{error_msg}")
        
        # Load workbook
        self.current_workbook = self.excel_processor.load_workbook(file_path)
        
        # Print workbook info
        info = self.current_workbook.get_workbook_summary()
        console.print(f"✅ [green]Workbook loaded successfully[/green]")
        console.print(f"📊 Sheets: {info['total_sheets']}")
        console.print(f"📈 Total rows: {info['total_rows']:,}")
        console.print(f"📋 Total columns: {info['total_columns']:,}")
        console.print(f"💾 File size: {info['file_size_mb']:.2f} MB")
    
    def _process_sheet(self, sheet: ExcelSheet) -> None:
        """Process individual Excel sheet."""
        self.current_sheet = sheet
        console.print(f"\n📋 [bold cyan]Processing sheet: {sheet.name}[/bold cyan]")
        
        # Generate schema
        table_schema = self._generate_table_schema(sheet)
        
        # Create table
        self._create_table(table_schema)
        
        # Process data
        self._process_sheet_data(sheet, table_schema)
        
        # Create indexes and constraints
        if self.config.create_indexes:
            self._create_indexes(table_schema)
        
        if self.config.create_constraints:
            self._create_constraints(table_schema)
    
    def _generate_table_schema(self, sheet: ExcelSheet) -> TableSchema:
        """Generate database table schema from Excel sheet."""
        console.print("🏗️ [yellow]Generating table schema...[/yellow]")
        
        # Use schema generator to create optimal schema
        table_schema = self.schema_generator.generate_schema(
            sheet=sheet,
            config=self.config
        )
        
        # Print schema information
        console.print(f"✅ [green]Schema generated: {table_schema.name}[/green]")
        console.print(f"📊 Columns: {len(table_schema.columns)}")
        
        # Show column details
        table = Table(title="Table Schema")
        table.add_column("Column", style="cyan")
        table.add_column("Type", style="green")
        table.add_column("Nullable", style="yellow")
        table.add_column("Primary Key", style="red")
        
        for col in table_schema.columns:
            table.add_row(
                col.name,
                col.data_type.value,
                "Yes" if col.nullable else "No",
                "Yes" if col.primary_key else "No"
            )
        
        console.print(table)
        return table_schema
    
    def _create_table(self, table_schema: TableSchema) -> None:
        """Create database table."""
        console.print("🗄️ [yellow]Creating database table...[/yellow]")
        
        try:
            # Check if table exists
            if self.schema_manager.table_exists(table_schema.name):
                console.print(f"⚠️ [yellow]Table '{table_schema.name}' already exists[/yellow]")
                # Option to drop and recreate or append
                if self.config.output_table:
                    console.print("📝 [blue]Appending to existing table[/blue]")
                else:
                    # Drop and recreate
                    self.schema_manager.drop_table(table_schema.name)
                    console.print("🗑️ [blue]Dropped existing table[/blue]")
            
            # Create table
            self.schema_manager.create_table(table_schema)
            console.print(f"✅ [green]Table '{table_schema.name}' created successfully[/green]")
            
        except Exception as e:
            logger.error(f"Failed to create table: {str(e)}")
            raise
    
    def _process_sheet_data(self, sheet: ExcelSheet, table_schema: TableSchema) -> None:
        """Process and insert sheet data."""
        console.print("📊 [yellow]Processing sheet data...[/yellow]")
        
        try:
            # Get sheet data
            df = self.excel_processor.get_sheet_data(
                self.current_workbook.file_path,
                sheet.name
            )
            
            # Apply filters
            if self.config.filters:
                df = self.data_processor.apply_filters(df, self.config.filters)
                console.print(f"🔍 [blue]Applied {len(self.config.filters)} filters[/blue]")
            
            # Validate data against schema
            validation_errors = table_schema.validate_data(df.to_dict('records'))
            if validation_errors:
                console.print(f"⚠️ [yellow]Found {len(validation_errors)} validation warnings[/yellow]")
                for error in validation_errors[:5]:  # Show first 5 errors
                    console.print(f"  • {error}")
                if len(validation_errors) > 5:
                    console.print(f"  ... and {len(validation_errors) - 5} more")
            
            # Process data in batches
            total_rows = len(df)
            self.total_rows = total_rows
            self.processed_rows = 0
            
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TaskProgressColumn(),
                console=console
            ) as progress:
                task = progress.add_task("Inserting data...", total=total_rows)
                
                for batch_start in range(0, total_rows, self.config.batch_size):
                    batch_end = min(batch_start + self.config.batch_size, total_rows)
                    batch_df = df.iloc[batch_start:batch_end]
                    
                    # Insert batch
                    self.db_operations.insert_data(
                        table_name=table_schema.name,
                        data=batch_df.to_dict('records'),
                        batch_size=self.config.batch_size
                    )
                    
                    # Update progress
                    self.processed_rows = batch_end
                    progress.update(task, completed=batch_end)
            
            console.print(f"✅ [green]Data inserted successfully: {total_rows:,} rows[/green]")
            
        except Exception as e:
            logger.error(f"Failed to process sheet data: {str(e)}")
            raise
    
    def _create_indexes(self, table_schema: TableSchema) -> None:
        """Create database indexes."""
        if not table_schema.indexes:
            return
        
        console.print("🔍 [yellow]Creating indexes...[/yellow]")
        
        try:
            for index in table_schema.indexes:
                self.schema_manager.create_index(table_schema.name, index)
                console.print(f"✅ [green]Index '{index.name}' created[/green]")
        except Exception as e:
            logger.warning(f"Failed to create some indexes: {str(e)}")
            console.print(f"⚠️ [yellow]Some indexes could not be created[/yellow]")
    
    def _create_constraints(self, table_schema: TableSchema) -> None:
        """Create database constraints."""
        if not table_schema.constraints:
            return
        
        console.print("🔒 [yellow]Creating constraints...[/yellow]")
        
        try:
            for constraint in table_schema.constraints:
                self.schema_manager.create_constraint(table_schema.name, constraint)
                console.print(f"✅ [green]Constraint '{constraint.name}' created[/green]")
        except Exception as e:
            logger.warning(f"Failed to create some constraints: {str(e)}")
            console.print(f"⚠️ [yellow]Some constraints could not be created[/yellow]")
    
    def _print_summary(self) -> None:
        """Print ingestion summary."""
        console.print("\n" + "="*60)
        console.print("🎯 [bold green]INGESTION SUMMARY[/bold green]")
        console.print("="*60)
        
        if self.current_workbook:
            console.print(f"📁 File: {self.current_workbook.file_path}")
            console.print(f"📊 Total sheets: {self.current_workbook.total_sheets}")
            console.print(f"📈 Total rows processed: {self.total_rows:,}")
            console.print(f"📋 Total columns: {self.current_workbook.get_total_columns()}")
        
        if self.current_sheet:
            console.print(f"📋 Current sheet: {self.current_sheet.name}")
            console.print(f"📊 Sheet rows: {self.current_sheet.row_count:,}")
            console.print(f"📋 Sheet columns: {self.current_sheet.column_count}")
        
        console.print(f"✅ Rows processed: {self.processed_rows:,}")
        
        if self.errors:
            console.print(f"❌ Errors: {len(self.errors)}")
            for error in self.errors[:3]:
                console.print(f"  • {error}")
            if len(self.errors) > 3:
                console.print(f"  ... and {len(self.errors) - 3} more")
        
        if self.warnings:
            console.print(f"⚠️ Warnings: {len(self.warnings)}")
            for warning in self.warnings[:3]:
                console.print(f"  • {warning}")
            if len(self.warnings) > 3:
                console.print(f"  ... and {len(self.warnings) - 3} more")
        
        console.print("="*60)
    
    def preview_data(self, file_path: Union[str, Path], sheet_name: Optional[str] = None, rows: int = 10) -> None:
        """Preview Excel data without ingesting."""
        try:
            console.print(f"\n👀 [bold blue]Data Preview[/bold blue]")
            console.print(f"📁 File: {file_path}")
            
            # Load workbook
            workbook = self.excel_processor.load_workbook(file_path)
            
            # Select sheet
            if sheet_name:
                sheet = workbook.get_sheet_by_name(sheet_name)
                if not sheet:
                    raise ValueError(f"Sheet '{sheet_name}' not found")
                sheets_to_show = [sheet]
            else:
                sheets_to_show = workbook.sheets[:3]  # Show first 3 sheets
            
            for sheet in sheets_to_show:
                console.print(f"\n📋 [bold cyan]Sheet: {sheet.name}[/bold cyan]")
                
                # Get data
                df = self.excel_processor.get_sheet_data(file_path, sheet.name)
                
                # Show preview
                preview_df = df.head(rows)
                
                # Create table
                table = Table(title=f"Preview of {sheet.name} (first {len(preview_df)} rows)")
                
                # Add columns
                for col in preview_df.columns:
                    table.add_column(col, style="cyan")
                
                # Add rows
                for _, row in preview_df.iterrows():
                    table.add_row(*[str(val) if val is not None and str(val).lower() != 'nan' else "NULL" for val in row])
                
                console.print(table)
                
                # Show statistics
                console.print(f"📊 Total rows: {len(df):,}")
                console.print(f"📋 Total columns: {len(df.columns)}")
                console.print(f"🔍 Data types: {dict(df.dtypes)}")
        
        except Exception as e:
            logger.error(f"Preview failed: {str(e)}")
            console.print(f"\n❌ [bold red]Preview failed: {str(e)}[/bold red]")
    
    def cleanup(self) -> None:
        """Cleanup resources."""
        try:
            if self.db_connection:
                self.db_connection.disconnect()
            console.print("🧹 [blue]Cleanup completed[/blue]")
        except Exception as e:
            logger.warning(f"Cleanup warning: {str(e)}")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.cleanup()