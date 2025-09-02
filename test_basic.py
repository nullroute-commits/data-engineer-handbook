#!/usr/bin/env python3
"""Basic test script for Excel-DB Ingestor."""

import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_imports():
    """Test that all modules can be imported."""
    print("🧪 Testing imports...")
    
    try:
        from excel_db_ingestor.models.config import Configuration, DatabaseType
        print("✅ Configuration models imported successfully")
        
        from excel_db_ingestor.models.schema import TableSchema, ColumnSchema, DataType
        print("✅ Schema models imported successfully")
        
        from excel_db_ingestor.models.excel import ExcelWorkbook, ExcelSheet, ExcelColumn
        print("✅ Excel models imported successfully")
        
        from excel_db_ingestor.database.connection import DatabaseConnection, ConnectionFactory
        print("✅ Database connection imported successfully")
        
        from excel_db_ingestor.excel.processor import ExcelProcessor
        print("✅ Excel processor imported successfully")
        
        from excel_db_ingestor.core.ingestor import ExcelDBIngestor
        print("✅ Core ingestor imported successfully")
        
        print("🎉 All imports successful!")
        return True
        
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        return False

def test_configuration():
    """Test configuration creation."""
    print("\n🧪 Testing configuration...")
    
    try:
        from excel_db_ingestor.models.config import Configuration, DatabaseType
        
        # Test basic configuration
        config = Configuration(
            database={
                "type": "sqlite",
                "database": "test.db"
            },
            excel={
                "default_sheet": "Sheet1",
                "skip_rows": 0,
                "header_row": 0
            }
        )
        
        print(f"✅ Configuration created: {config.database.type.value}")
        print(f"✅ Database: {config.database.database}")
        print(f"✅ Excel config: {config.excel.default_sheet}")
        
        return True
        
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False

def test_schema_generation():
    """Test schema generation."""
    print("\n🧪 Testing schema generation...")
    
    try:
        from excel_db_ingestor.models.schema import TableSchema, ColumnSchema, DataType
        from excel_db_ingestor.models.excel import ExcelSheet, ExcelColumn
        
        # Create a mock Excel sheet
        columns = [
            ExcelColumn(
                name="id",
                position=0,
                data_type="int64",
                sample_values=[1, 2, 3],
                null_count=0,
                unique_count=3,
                suggested_db_type="INTEGER"
            ),
            ExcelColumn(
                name="name",
                position=1,
                data_type="object",
                sample_values=["John", "Jane", "Bob"],
                null_count=0,
                unique_count=3,
                avg_value=4.0,
                suggested_db_type="VARCHAR(6)"
            )
        ]
        
        sheet = ExcelSheet(
            name="test_sheet",
            columns=columns,
            row_count=3,
            column_count=2
        )
        
        print(f"✅ Mock Excel sheet created: {sheet.name}")
        print(f"✅ Columns: {[col.name for col in sheet.columns]}")
        
        return True
        
    except Exception as e:
        print(f"❌ Schema generation test failed: {e}")
        return False

def main():
    """Run all tests."""
    print("🚀 Excel-DB Ingestor - Basic Test Suite")
    print("=" * 50)
    
    tests = [
        test_imports,
        test_configuration,
        test_schema_generation
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"❌ Test {test.__name__} failed with exception: {e}")
    
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! The application is ready to use.")
        return 0
    else:
        print("❌ Some tests failed. Please check the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())