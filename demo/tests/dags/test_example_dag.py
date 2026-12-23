#  Copyright (c) 2026 by the Eozilla team and contributors
#  Permissions are hereby granted under the terms of the Apache 2.0 License:
#  https://opensource.org/license/apache-2-0.

from pathlib import Path

from airflow.models import DagBag

DAGS_FOLDER = Path(__file__).parents[2] / "dags"


def test_dags_load():
    dagbag = DagBag(dag_folder=DAGS_FOLDER, include_examples=False)
    assert dagbag.import_errors == {}
    assert set(dagbag.dags) == {path.stem for path in DAGS_FOLDER.glob("*.py")}
