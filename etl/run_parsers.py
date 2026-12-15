from pathlib import Path

def verify_path(path: str | Path, *, is_folder=False) -> Path:
    """
    Validates target path.
    Args:
        path (str | Path): Target path
    Returns:
        Validated path.
    """
    try:
        path = Path(path) if not isinstance(path, Path) else path
    except TypeError as e:
        raise TypeError(f"ETL Failure: Path {path} is not a path and could not be converted to one.") from e
    if not path.exists():
        raise FileNotFoundError(f"ETL Failure: Path {path} does not exist.")
    if not is_folder and path.is_dir():
        raise IsADirectoryError(f"ETL Failure: Path {path} is a directory, not a file.")
    if is_folder and not path.is_dir():
        raise NotADirectoryError(f"ETL Failure: Path {path} is a file, not a directory.")
    return path
