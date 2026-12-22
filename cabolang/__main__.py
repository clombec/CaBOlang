# SPDX-License-Identifier: AGPL-3.0-or-later
"""Entry point: python -m cabolang (see cli.py)."""
import sys

from .cli import main

sys.exit(main())
