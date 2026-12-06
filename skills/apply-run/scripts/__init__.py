"""Apply Anywhere portable engine package."""

try:
    from .apply_anywhere import main
except ImportError:
    from apply_anywhere import main  # type: ignore[no-redef]

__all__ = ["main"]
