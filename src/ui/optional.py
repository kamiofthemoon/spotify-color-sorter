from importlib import import_module
from typing import Callable


def load(module_path: str, function: str) -> Callable | None:
    """Return ``module_path.function`` if it exists, else None."""
    try:
        module = import_module(module_path)
    except ImportError:
        return None
    return getattr(module, function, None)
