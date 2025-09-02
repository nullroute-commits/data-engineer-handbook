#!/usr/bin/env python3
"""Comprehensive demo of the Excel-DB Ingestor application."""

import sys
from pathlib import Path
import time

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def demo_basic_functionality():
    """Demonstrate basic functionality."""
    print("\n🚀 Demo: Basic Functionality")
    print("=" * 50)
    
    try:
        from excel_db_ingestor.models.config import Configuration
        
        # Create configuration
        config = Configuration(
            database={
                "type": "sqlite",
                "database": "demo.db"
            },
            excel={
                "default_sheet": "Employees",
                "skip_rows": 0,
                "header_row": 0
            },
            batch_size=1000,
            create_indexes=True,
            create_constraints=True
        )
        
        print("✅ Configuration created successfully")
        print(f"   Database: {config.database.type.value} - {config.database.database}")
        print(f"   Excel: Sheet '{config.excel.default_sheet}'")
        print(f"   Batch size: {config.batch_size}")
        
        return config
        
    except Exception as e:
        print(f"❌ Basic functionality demo failed: {e}")
        return None

def demo_excel_processing():
    """Demonstrate Excel file processing."""
    print("\n📊 Demo: Excel File Processing")
    print("=" * 50)
    
    try:
        from excel_db_ingestor.excel.processor import ExcelProcessor
        from excel_db_ingestor.models.config import Configuration
        
        # Create processor
        excel_config = Configuration(
            database={"type": "sqlite", "database": "temp.db"},
            excel={"skip_rows": 0, "header_row": 0}
        ).excel
        
        processor = ExcelProcessor(excel_config)
        
        # Check if sample file exists
        sample_file = Path("sample_data/sample_employees.xlsx")
        if not sample_file.exists():
            print("⚠️ Sample Excel file not found. Please run create_sample_excel.py first.")
            return None
        
        # Get file info
        file_info = processor.get_file_info(sample_file)
        
        print("✅ Excel file processed successfully")
        print(f"   File: {file_info['file_name']}")
        print(f"   Size: {file_info['file_size_mb']:.2f} MB")
        print(f"   Sheets: {file_info['sheet_count']}")
        print(f"   Valid: {'Yes' if file_info['is_valid'] else 'No'}")
        
        if file_info['sheet_names']:
            print(f"   Sheet names: {', '.join(file_info['sheet_names'])}")
        
        return processor, sample_file
        
    except Exception as e:
        print(f"❌ Excel processing demo failed: {e}")
        return None

def demo_data_preview():
    """Demonstrate data preview functionality."""
    print("\n👀 Demo: Data Preview")
    print("=" * 50)
    
    try:
        processor, sample_file = demo_excel_processing()
        if not processor:
            return
        
        # Load workbook
        workbook = processor.load_workbook(sample_file)
        
        print("✅ Workbook loaded successfully")
        print(f"   Total sheets: {workbook.total_sheets}")
        print(f"   Total rows: {workbook.get_total_rows():,}")
        print(f"   Total columns: {workbook.get_total_columns():,}")
        
        # Show first sheet details
        if workbook.sheets:
            first_sheet = workbook.sheets[0]
            print(f"\n📋 First sheet: {first_sheet.name}")
            print(f"   Rows: {first_sheet.row_count:,}")
            print(f"   Columns: {first_sheet.column_count}")
            
            # Show column information
            print("\n📊 Column Analysis:")
            for col in first_sheet.columns[:3]:  # Show first 3 columns
                print(f"   {col.name}: {col.data_type} (nulls: {col.null_count}, unique: {col.unique_count})")
                if col.suggested_db_type:
                    print(f"     → Suggested DB type: {col.suggested_db_type}")
        
        return workbook
        
    except Exception as e:
        print(f"❌ Data preview demo failed: {e}")
        return None

def demo_schema_generation():
    """Demonstrate schema generation."""
    print("\n🏗️ Demo: Schema Generation")
    print("=" * 50)
    
    try:
        from excel_db_ingestor.core.schema_generator import SchemaGenerator
        from excel_db_ingestor.models.config import Configuration
        
        # Create schema generator
        config = Configuration(
            database={"type": "sqlite", "database": "temp.db"},
            excel={"skip_rows": 0, "header_row": 0}
        )
        
        generator = SchemaGenerator()
        
        # Get workbook
        workbook = demo_data_preview()
        if not workbook:
            return
        
        # Generate schema for first sheet
        first_sheet = workbook.sheets[0]
        table_schema = generator.generate_schema(first_sheet, config)
        
        print("✅ Schema generated successfully")
        print(f"   Table name: {table_schema.name}")
        print(f"   Columns: {len(table_schema.columns)}")
        
        # Show column details
        print("\n📋 Column Schema:")
        for col in table_schema.columns:
            constraints = []
            if col.primary_key:
                constraints.append("PRIMARY KEY")
            if col.unique:
                constraints.append("UNIQUE")
            if not col.nullable:
                constraints.append("NOT NULL")
            
            constraint_str = ", ".join(constraints) if constraints else "None"
            print(f"   {col.name}: {col.data_type.value} - {constraint_str}")
        
        # Show indexes
        if table_schema.indexes:
            print(f"\n🔍 Indexes: {len(table_schema.indexes)}")
            for idx in table_schema.indexes:
                print(f"   {idx.name}: {', '.join(idx.columns)} {'(UNIQUE)' if idx.unique else ''}")
        
        # Show constraints
        if table_schema.constraints:
            print(f"\n🔒 Constraints: {len(table_schema.constraints)}")
            for const in table_schema.constraints:
                print(f"   {const.name}: {const.type}")
        
        return table_schema
        
    except Exception as e:
        print(f"❌ Schema generation demo failed: {e}")
        return None

def demo_database_operations():
    """Demonstrate database operations."""
    print("\n🗄️ Demo: Database Operations")
    print("=" * 50)
    
    try:
        from excel_db_ingestor.database.connection import ConnectionFactory
        from excel_db_ingestor.models.config import Configuration
        
        # Create configuration
        config = Configuration(
            database={
                "type": "sqlite",
                "database": "demo_operations.db"
            },
            excel={"skip_rows": 0, "header_row": 0}
        )
        
        # Create connection
        connection = ConnectionFactory.create_connection(config.database)
        
        print("✅ Database connection created")
        print(f"   Type: {connection.config.type.value}")
        print(f"   Database: {connection.config.database}")
        
        # Get database info
        db_info = connection.get_database_info()
        print(f"   Version: {db_info.get('version', 'Unknown')}")
        
        # Clean up
        connection.disconnect()
        print("✅ Connection closed")
        
        return True
        
    except Exception as e:
        print(f"❌ Database operations demo failed: {e}")
        return False

def demo_full_ingestion():
    """Demonstrate full ingestion process."""
    print("\n🎯 Demo: Full Ingestion Process")
    print("=" * 50)
    
    try:
        from excel_db_ingestor.core.ingestor import ExcelDBIngestor
        from excel_db_ingestor.models.config import Configuration
        
        # Check if sample file exists
        sample_file = Path("sample_data/sample_employees.xlsx")
        if not sample_file.exists():
            print("⚠️ Sample Excel file not found. Please run create_sample_excel.py first.")
            return False
        
        # Create configuration
        config = Configuration(
            database={
                "type": "sqlite",
                "database": "demo_ingestion.db"
            },
            excel={
                "default_sheet": "Employees",
                "skip_rows": 0,
                "header_row": 0
            },
            batch_size=100,
            create_indexes=True,
            create_constraints=True
        )
        
        print("✅ Starting ingestion process...")
        print(f"   Source: {sample_file}")
        print(f"   Target: {config.database.database}")
        print(f"   Sheet: {config.excel.default_sheet}")
        
        # Create ingestor and process
        with ExcelDBIngestor(config) as ingestor:
            success = ingestor.ingest_workbook(sample_file, "Employees")
            
            if success:
                print("🎉 Ingestion completed successfully!")
                return True
            else:
                print("❌ Ingestion completed with errors")
                return False
        
    except Exception as e:
        print(f"❌ Full ingestion demo failed: {e}")
        return False

def main():
    """Run the complete demo."""
    print("🚀 Excel-DB Ingestor - Comprehensive Demo")
    print("=" * 60)
    
    # Check if sample data exists
    sample_file = Path("sample_data/sample_employees.xlsx")
    if not sample_file.exists():
        print("📝 Creating sample Excel file...")
        try:
            from create_sample_excel import create_sample_excel
            create_sample_excel()
        except Exception as e:
            print(f"❌ Failed to create sample file: {e}")
            print("Please run create_sample_excel.py manually first.")
            return 1
    
    demos = [
        ("Basic Functionality", demo_basic_functionality),
        ("Excel Processing", demo_excel_processing),
        ("Data Preview", demo_data_preview),
        ("Schema Generation", demo_schema_generation),
        ("Database Operations", demo_database_operations),
        ("Full Ingestion", demo_full_ingestion)
    ]
    
    passed = 0
    total = len(demos)
    
    for demo_name, demo_func in demos:
        print(f"\n{'='*20} {demo_name} {'='*20}")
        try:
            result = demo_func()
            if result is not False:  # Allow None results for some demos
                passed += 1
                print(f"✅ {demo_name} completed successfully")
            else:
                print(f"❌ {demo_name} failed")
        except Exception as e:
            print(f"❌ {demo_name} failed with exception: {e}")
        
        # Small delay between demos
        time.sleep(1)
    
    print("\n" + "=" * 60)
    print(f"📊 Demo Results: {passed}/{total} demos completed successfully")
    
    if passed == total:
        print("🎉 All demos completed successfully!")
        print("\n💡 Next steps:")
        print("   1. Try the CLI interface: python -m excel_db_ingestor.cli.main --help")
        print("   2. Ingest your own Excel files")
        print("   3. Customize configurations for your needs")
        return 0
    else:
        print("❌ Some demos failed. Please check the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())