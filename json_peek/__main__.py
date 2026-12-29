"""Allow running json-peek via ``python -m json_peek``."""

import sys

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
