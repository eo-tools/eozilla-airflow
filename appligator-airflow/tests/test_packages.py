#  Copyright (c) 2025-2027 by the Eozilla team and contributors
#  Permissions are hereby granted under the terms of the Apache 2.0 License:
#  https://opensource.org/license/apache-2-0.

from importlib.metadata import version

import appligator_airflow


def test_version_matches_distribution():
    assert appligator_airflow.__version__ == version("appligator-airflow")
