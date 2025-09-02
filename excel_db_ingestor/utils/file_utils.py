"""File utility functions for the Excel-DB Ingestor application."""

import os
from pathlib import Path
from typing import Union, Tuple, List


def validate_file_path(file_path: Union[str, Path]) -> Tuple[bool, List[str]]:
    """Validate file path and return validation results."""
    errors = []
    
    # Convert to Path object
    path = Path(file_path)
    
    # Check if file exists
    if not path.exists():
        errors.append(f"File does not exist: {path}")
        return False, errors
    
    # Check if it's a file (not directory)
    if not path.is_file():
        errors.append(f"Path is not a file: {path}")
        return False, errors
    
    # Check file size
    try:
        file_size = path.stat().st_size
        if file_size == 0:
            errors.append("File is empty")
        elif file_size > 100 * 1024 * 1024:  # 100MB limit
            errors.append("File size exceeds 100MB limit")
    except Exception as e:
        errors.append(f"Could not read file size: {str(e)}")
    
    # Check file extension
    if not is_valid_excel_extension(path.suffix):
        errors.append(f"Invalid file extension: {path.suffix}")
    
    return len(errors) == 0, errors


def is_valid_excel_extension(extension: str) -> bool:
    """Check if file extension is a valid Excel extension."""
    valid_extensions = {'.xlsx', '.xls', '.xlsm', '.xlsb'}
    return extension.lower() in valid_extensions


def get_file_size(file_path: Union[str, Path]) -> int:
    """Get file size in bytes."""
    path = Path(file_path)
    return path.stat().st_size


def get_file_size_mb(file_path: Union[str, Path]) -> float:
    """Get file size in megabytes."""
    bytes_size = get_file_size(file_path)
    return bytes_size / (1024 * 1024)


def get_file_extension(file_path: Union[str, Path]) -> str:
    """Get file extension."""
    path = Path(file_path)
    return path.suffix.lower()


def get_file_name(file_path: Union[str, Path]) -> str:
    """Get file name without extension."""
    path = Path(file_path)
    return path.stem


def get_file_directory(file_path: Union[str, Path]) -> str:
    """Get file directory path."""
    path = Path(file_path)
    return str(path.parent)


def create_output_path(input_path: Union[str, Path], output_dir: Union[str, Path], 
                      suffix: str = "_processed") -> Path:
    """Create output file path based on input file."""
    input_path = Path(input_path)
    output_dir = Path(output_dir)
    
    # Create output directory if it doesn't exist
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Create output filename
    output_name = f"{input_path.stem}{suffix}{input_path.suffix}"
    
    return output_dir / output_name


def ensure_directory_exists(directory_path: Union[str, Path]) -> None:
    """Ensure directory exists, create if it doesn't."""
    path = Path(directory_path)
    path.mkdir(parents=True, exist_ok=True)


def list_excel_files(directory_path: Union[str, Path]) -> List[Path]:
    """List all Excel files in directory."""
    directory = Path(directory_path)
    excel_files = []
    
    if directory.exists() and directory.is_dir():
        for file_path in directory.iterdir():
            if file_path.is_file() and is_valid_excel_extension(file_path.suffix):
                excel_files.append(file_path)
    
    return excel_files


def get_file_modification_time(file_path: Union[str, Path]) -> float:
    """Get file modification time as timestamp."""
    path = Path(file_path)
    return path.stat().st_mtime


def is_file_older_than(file_path: Union[str, Path], days: int) -> bool:
    """Check if file is older than specified number of days."""
    import time
    
    file_time = get_file_modification_time(file_path)
    current_time = time.time()
    days_in_seconds = days * 24 * 60 * 60
    
    return (current_time - file_time) > days_in_seconds