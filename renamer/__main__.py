"""Entry point: ``python -m renamer`` opens the GUI; arguments run the CLI."""
import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
