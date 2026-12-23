#  Copyright (c) 2025-2026 by the Eozilla team and contributors
#  Permissions are hereby granted under the terms of the Apache 2.0 License:
#  https://opensource.org/license/apache-2-0.

"""Appligator generators for Airflow DAGs and the image that runs their tasks."""

from .config import AirflowDagConfig, AirflowImageConfig
from .generator import (
    AirflowDagGenerator,
    AirflowImageGenerator,
    dag_generator,
    image_generator,
)

__all__ = [
    "AirflowDagConfig",
    "AirflowDagGenerator",
    "AirflowImageConfig",
    "AirflowImageGenerator",
    "dag_generator",
    "image_generator",
]
