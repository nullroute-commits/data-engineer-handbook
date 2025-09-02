# 🚀 Excel-DB Ingestor

A powerful Python CLI application for ingesting Excel workbooks as database tables with configurable data types and filtering capabilities. Built following OOP principles and PEP8 standards.

## ✨ Features

- **📊 Excel Processing**: Parse Excel workbooks and extract sheet data
- **🗄️ Database Integration**: Support for PostgreSQL, MySQL, and SQLite
- **🔧 Data Type Configuration**: Customizable data types for each column
- **🎯 Advanced Filtering**: Row and column-level filtering capabilities
- **🏗️ Schema Generation**: Automatic table schema creation and optimization
- **📝 Interactive CLI**: User-friendly command-line interface with rich output
- **⚡ Performance Optimized**: Efficient data processing and bulk loading
- **🔒 Data Validation**: Comprehensive data quality checks and error handling

## 🏗️ Architecture

The application follows a modular, object-oriented design with clear separation of concerns:

```
excel_db_ingestor/
├── core/           # Core business logic
├── database/       # Database connection and operations
├── excel/          # Excel file processing
├── models/         # Data models and schemas
├── cli/            # Command-line interface
├── utils/          # Utility functions
└── tests/          # Test suite
```

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/your-org/excel-db-ingestor.git
cd excel-db-ingestor

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e .
```

### Basic Usage

```bash
# Ingest Excel file to database
excel-db ingest --file data.xlsx --database postgresql://user:pass@localhost/db

# Interactive mode with configuration
excel-db interactive --file data.xlsx

# Preview data before ingestion
excel-db preview --file data.xlsx --sheet "Sheet1"
```

## 📋 Requirements

- Python 3.8+
- PostgreSQL, MySQL, or SQLite
- Excel files (.xlsx, .xls)

## 🔧 Configuration

The application supports configuration through:

- Environment variables
- Configuration files (YAML/JSON)
- Command-line arguments
- Interactive prompts

### Example Configuration

```yaml
database:
  type: postgresql
  host: localhost
  port: 5432
  database: mydb
  username: user
  password: pass

excel:
  default_sheet: Sheet1
  skip_rows: 0
  header_row: 0

data_types:
  id: INTEGER
  name: VARCHAR(255)
  created_at: TIMESTAMP
  amount: DECIMAL(10,2)

filters:
  - column: status
    condition: equals
    value: active
```

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=excel_db_ingestor

# Run specific test categories
pytest -m unit
pytest -m integration
```

## 📚 Documentation

- [User Guide](docs/user-guide.md)
- [API Reference](docs/api-reference.md)
- [Configuration Guide](docs/configuration.md)
- [Examples](docs/examples.md)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built with inspiration from the Data Engineering Handbook
- Leverages best practices from the data engineering community
- Special thanks to contributors and maintainers

## 📞 Support

- 📧 Email: support@dataexpert.io
- 💬 Discord: [DataExpert.io Community](https://discord.gg/JGumAXncAK)
- 📖 Documentation: [docs.dataexpert.io](https://docs.dataexpert.io)
- 🐛 Issues: [GitHub Issues](https://github.com/your-org/excel-db-ingestor/issues)
