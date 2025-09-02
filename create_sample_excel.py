#!/usr/bin/env python3
"""Create a sample Excel file for testing the Excel-DB Ingestor."""

import pandas as pd
from pathlib import Path

def create_sample_excel():
    """Create a sample Excel file with various data types."""
    
    # Sample data
    data = {
        'id': [1, 2, 3, 4, 5],
        'name': ['John Doe', 'Jane Smith', 'Bob Johnson', 'Alice Brown', 'Charlie Wilson'],
        'age': [25, 30, 35, 28, 32],
        'salary': [50000.50, 60000.75, 70000.25, 55000.00, 65000.50],
        'department': ['Engineering', 'Marketing', 'Engineering', 'HR', 'Sales'],
        'hire_date': ['2020-01-15', '2019-03-20', '2018-07-10', '2021-02-01', '2020-11-15'],
        'is_manager': [False, True, False, False, True],
        'rating': [4.5, 4.8, 4.2, 4.6, 4.7]
    }
    
    # Create DataFrame
    df = pd.DataFrame(data)
    
    # Create output directory
    output_dir = Path("sample_data")
    output_dir.mkdir(exist_ok=True)
    
    # Save to Excel
    output_file = output_dir / "sample_employees.xlsx"
    
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Employees', index=False)
        
        # Create a second sheet with different data
        sales_data = {
            'product_id': ['P001', 'P002', 'P003', 'P004', 'P005'],
            'product_name': ['Laptop', 'Mouse', 'Keyboard', 'Monitor', 'Headphones'],
            'category': ['Electronics', 'Accessories', 'Accessories', 'Electronics', 'Accessories'],
            'price': [999.99, 29.99, 79.99, 299.99, 149.99],
            'stock': [50, 200, 150, 75, 100],
            'supplier': ['TechCorp', 'AccessPro', 'AccessPro', 'TechCorp', 'AudioMax']
        }
        
        sales_df = pd.DataFrame(sales_data)
        sales_df.to_excel(writer, sheet_name='Products', index=False)
    
    print(f"✅ Sample Excel file created: {output_file}")
    print(f"📊 File contains 2 sheets:")
    print(f"   - Employees: {len(df)} rows, {len(df.columns)} columns")
    print(f"   - Products: {len(sales_df)} rows, {len(sales_df.columns)} columns")
    
    return output_file

if __name__ == "__main__":
    create_sample_excel()