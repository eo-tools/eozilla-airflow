#  Copyright (c) 2025-2026 by the Eozilla team and contributors
#  Permissions are hereby granted under the terms of the Apache 2.0 License:
#  https://opensource.org/license/apache-2-0.

"""Airflow plugins for Eozilla's Wraptile and Appligator."""

from importlib.metadata import version

__version__ = version("eozilla-airflow")

__all__ = [
    "__version__",
]
