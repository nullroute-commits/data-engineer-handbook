"""Main CLI interface for the Excel-DB Ingestor application."""

import click
import logging
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.table import Table
from rich.syntax import Syntax
import yaml
import json

from ..core.ingestor import ExcelDBIngestor
from ..models.config import Configuration, DatabaseType
from ..excel.processor import ExcelProcessor

console = Console()


def setup_logging(verbose: bool) -> None:
    """Setup logging configuration."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


def print_banner() -> None:
    """Print application banner."""
    banner = """
    ╔══════════════════════════════════════════════════════════════╗
    ║                    🚀 Excel-DB Ingestor                     ║
    ║                                                              ║
    ║         Convert Excel workbooks to database tables          ║
    ║         with configurable data types and filtering          ║
    ╚══════════════════════════════════════════════════════════════╝
    """
    console.print(Panel(banner, style="bold blue"))


@click.group()
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose logging')
@click.option('--config', '-c', type=click.Path(exists=True), help='Configuration file path')
@click.pass_context
def cli(ctx, verbose, config):
    """Excel-DB Ingestor - Convert Excel workbooks to database tables."""
    setup_logging(verbose)
    
    # Load configuration if provided
    if config:
        try:
            ctx.obj = Configuration.from_file(config)
            console.print(f"✅ [green]Configuration loaded from: {config}[/green]")
        except Exception as e:
            console.print(f"❌ [red]Failed to load configuration: {str(e)}[/red]")
            ctx.exit(1)
    else:
        ctx.obj = None
    
    print_banner()


@cli.command()
@click.argument('file_path', type=click.Path(exists=True))
@click.option('--sheet', '-s', help='Specific sheet name to process')
@click.option('--database', '-d', help='Database connection string')
@click.option('--output-table', '-t', help='Output table name')
@click.option('--batch-size', '-b', type=int, default=1000, help='Batch size for data insertion')
@click.option('--create-indexes', is_flag=True, default=True, help='Create database indexes')
@click.option('--create-constraints', is_flag=True, default=True, help='Create database constraints')
@click.pass_context
def ingest(ctx, file_path, sheet, database, output_table, batch_size, create_indexes, create_constraints):
    """Ingest Excel workbook into database."""
    try:
        # Get or create configuration
        config = ctx.obj
        if not config:
            if database:
                # Create minimal configuration from command line
                config = Configuration(
                    database={
                        "type": "sqlite",  # Default to SQLite
                        "database": "excel_data.db"
                    },
                    excel={
                        "default_sheet": sheet,
                        "skip_rows": 0,
                        "header_row": 0
                    },
                    output_table=output_table,
                    batch_size=batch_size,
                    create_indexes=create_indexes,
                    create_constraints=create_constraints
                )
            else:
                console.print("❌ [red]No configuration provided. Use --config or --database option.[/red]")
                ctx.exit(1)
        
        # Override with command line options
        if database:
            config.database.connection_string = database
        if output_table:
            config.output_table = output_table
        if batch_size:
            config.batch_size = batch_size
        if create_indexes is not None:
            config.create_indexes = create_indexes
        if create_constraints is not None:
            config.create_constraints = create_constraints
        
        # Create ingestor and process
        with ExcelDBIngestor(config) as ingestor:
            success = ingestor.ingest_workbook(file_path, sheet)
            
            if success:
                console.print("\n🎉 [bold green]Ingestion completed successfully![/bold green]")
                ctx.exit(0)
            else:
                console.print("\n❌ [bold red]Ingestion completed with errors![/bold red]")
                ctx.exit(1)
                
    except Exception as e:
        console.print(f"\n❌ [bold red]Ingestion failed: {str(e)}[/bold red]")
        ctx.exit(1)


@cli.command()
@click.argument('file_path', type=click.Path(exists=True))
@click.option('--sheet', '-s', help='Specific sheet name to preview')
@click.option('--rows', '-r', type=int, default=10, help='Number of rows to preview')
def preview(file_path, sheet, rows):
    """Preview Excel data without ingesting."""
    try:
        # Create minimal configuration for preview
        config = Configuration(
            database={"type": "sqlite", "database": "temp.db"},
            excel={"default_sheet": sheet, "skip_rows": 0, "header_row": 0}
        )
        
        with ExcelDBIngestor(config) as ingestor:
            ingestor.preview_data(file_path, sheet, rows)
            
    except Exception as e:
        console.print(f"\n❌ [bold red]Preview failed: {str(e)}[/bold red]")
        click.get_current_context().exit(1)


@cli.command()
@click.argument('file_path', type=click.Path(exists=True))
@click.option('--output', '-o', type=click.Path(), help='Output file path for analysis')
def analyze(file_path, output):
    """Analyze Excel file structure and data quality."""
    try:
        console.print(f"\n🔍 [bold blue]Analyzing Excel file: {file_path}[/bold blue]")
        
        # Create processor for analysis
        config = Configuration(
            database={"type": "sqlite", "database": "temp.db"},
            excel={"skip_rows": 0, "header_row": 0}
        )
        
        processor = ExcelProcessor(config.excel)
        
        # Get file info
        file_info = processor.get_file_info(file_path)
        
        # Display file information
        _display_file_info(file_info)
        
        # Save to file if requested
        if output:
            _save_file_info(file_info, output)
            console.print(f"\n💾 [green]Analysis saved to: {output}[/green]")
            
    except Exception as e:
        console.print(f"\n❌ [bold red]Analysis failed: {str(e)}[/bold red]")
        click.get_current_context().exit(1)


@cli.command()
@click.option('--template', '-t', type=click.Choice(['yaml', 'json']), default='yaml', help='Template format')
@click.option('--output', '-o', type=click.Path(), help='Output file path')
def config_template(template, output):
    """Generate configuration template."""
    try:
        # Create sample configuration
        sample_config = Configuration(
            database={
                "type": "postgresql",
                "host": "localhost",
                "port": 5432,
                "database": "my_database",
                "username": "my_user",
                "password": "my_password"
            },
            excel={
                "default_sheet": "Sheet1",
                "skip_rows": 0,
                "header_row": 0,
                "max_rows": None
            },
            data_types={
                "id": {
                    "column_name": "id",
                    "target_type": "INTEGER",
                    "nullable": False,
                    "primary_key": True,
                    "auto_increment": True
                },
                "name": {
                    "column_name": "name",
                    "target_type": "VARCHAR",
                    "length": 255,
                    "nullable": False
                }
            },
            filters=[
                {
                    "column": "status",
                    "condition": "equals",
                    "value": "active"
                }
            ],
            output_table="excel_data",
            batch_size=1000,
            create_indexes=True,
            create_constraints=True
        )
        
        # Convert to dict and format
        config_dict = sample_config.dict()
        
        if template == 'yaml':
            content = yaml.dump(config_dict, default_flow_style=False, indent=2, sort_keys=False)
            file_ext = '.yml'
        else:
            content = json.dumps(config_dict, indent=2, sort_keys=False)
            file_ext = '.json'
        
        # Display or save
        if output:
            output_path = Path(output)
            if not output_path.suffix:
                output_path = output_path.with_suffix(file_ext)
            
            with open(output_path, 'w') as f:
                f.write(content)
            
            console.print(f"✅ [green]Configuration template saved to: {output_path}[/green]")
        else:
            console.print(f"\n📝 [bold blue]Configuration Template ({template.upper()})[/bold blue]")
            syntax = Syntax(content, template, theme="monokai")
            console.print(syntax)
            
    except Exception as e:
        console.print(f"\n❌ [bold red]Failed to generate template: {str(e)}[/bold red]")
        click.get_current_context().exit(1)


@cli.command()
@click.option('--interactive', '-i', is_flag=True, help='Interactive configuration mode')
def configure(interactive):
    """Configure the application interactively."""
    try:
        if interactive:
            console.print("\n🎯 [bold blue]Interactive Configuration Mode[/bold blue]")
            console.print("This will guide you through creating a configuration file.")
            
            # Interactive configuration creation
            config = _interactive_config()
            
            # Save configuration
            output_file = "excel_db_config.yml"
            config.to_file(output_file)
            
            console.print(f"\n✅ [green]Configuration saved to: {output_file}[/green]")
            console.print("You can now use this configuration file with the --config option.")
        else:
            console.print("\n💡 [blue]Use --interactive flag to enter interactive configuration mode[/blue]")
            console.print("Or use the config-template command to generate a template.")
            
    except Exception as e:
        console.print(f"\n❌ [bold red]Configuration failed: {str(e)}[/bold red]")
        click.get_current_context().exit(1)


def _display_file_info(file_info: dict) -> None:
    """Display file information in a formatted table."""
    console.print(f"\n📊 [bold green]File Analysis Results[/bold green]")
    
    table = Table(title="File Information")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="green")
    
    table.add_row("File Path", file_info.get('file_path', 'N/A'))
    table.add_row("File Name", file_info.get('file_name', 'N/A'))
    table.add_row("File Size", f"{file_info.get('file_size_mb', 0):.2f} MB")
    table.add_row("Extension", file_info.get('extension', 'N/A'))
    table.add_row("Last Modified", file_info.get('last_modified', 'N/A'))
    table.add_row("Is Valid", "Yes" if file_info.get('is_valid', False) else "No")
    table.add_row("Sheet Count", str(file_info.get('sheet_count', 0)))
    
    console.print(table)
    
    # Show validation errors if any
    validation_errors = file_info.get('validation_errors', [])
    if validation_errors:
        console.print("\n❌ [red]Validation Errors:[/red]")
        for error in validation_errors:
            console.print(f"  • {error}")
    
    # Show sheet names if available
    sheet_names = file_info.get('sheet_names', [])
    if sheet_names:
        console.print(f"\n📋 [blue]Available Sheets:[/blue]")
        for sheet_name in sheet_names:
            console.print(f"  • {sheet_name}")


def _save_file_info(file_info: dict, output_path: str) -> None:
    """Save file information to file."""
    output_path = Path(output_path)
    
    if output_path.suffix.lower() in ['.yml', '.yaml']:
        with open(output_path, 'w') as f:
            yaml.dump(file_info, f, default_flow_style=False, indent=2)
    elif output_path.suffix.lower() == '.json':
        with open(output_path, 'w') as f:
            json.dump(file_info, f, indent=2)
    else:
        # Default to YAML
        output_path = output_path.with_suffix('.yml')
        with open(output_path, 'w') as f:
            yaml.dump(file_info, f, default_flow_style=False, indent=2)


def _interactive_config() -> Configuration:
    """Create configuration interactively."""
    console.print("\n🗄️ [bold blue]Database Configuration[/bold blue]")
    
    # Database type
    db_type = click.prompt(
        "Database type",
        type=click.Choice(['postgresql', 'mysql', 'sqlite']),
        default='sqlite'
    )
    
    if db_type == 'sqlite':
        database = click.prompt("Database file path", default="excel_data.db")
        db_config = {"type": db_type, "database": database}
    else:
        host = click.prompt("Host", default="localhost")
        port = click.prompt("Port", type=int, default=5432 if db_type == 'postgresql' else 3306)
        database = click.prompt("Database name")
        username = click.prompt("Username")
        password = click.prompt("Password", hide_input=True)
        
        db_config = {
            "type": db_type,
            "host": host,
            "port": port,
            "database": database,
            "username": username,
            "password": password
        }
    
    console.print("\n📊 [bold blue]Excel Configuration[/bold blue]")
    
    default_sheet = click.prompt("Default sheet name (optional)", default="")
    skip_rows = click.prompt("Rows to skip", type=int, default=0)
    header_row = click.prompt("Header row number", type=int, default=0)
    
    excel_config = {
        "default_sheet": default_sheet if default_sheet else None,
        "skip_rows": skip_rows,
        "header_row": header_row
    }
    
    console.print("\n⚙️ [bold blue]Processing Configuration[/bold blue]")
    
    batch_size = click.prompt("Batch size", type=int, default=1000)
    create_indexes = click.confirm("Create indexes?", default=True)
    create_constraints = click.confirm("Create constraints?", default=True)
    
    return Configuration(
        database=db_config,
        excel=excel_config,
        batch_size=batch_size,
        create_indexes=create_indexes,
        create_constraints=create_constraints
    )


def main():
    """Main CLI entry point."""
    try:
        cli()
    except KeyboardInterrupt:
        console.print("\n\n👋 [yellow]Operation cancelled by user[/yellow]")
    except Exception as e:
        console.print(f"\n❌ [bold red]Unexpected error: {str(e)}[/bold red]")
        raise


if __name__ == '__main__':
    main()