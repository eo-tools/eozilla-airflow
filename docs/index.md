---
icon: lucide/rocket
---

# Eozilla Airflow

`eozilla-airflow` connects [Eozilla](https://eozilla.github.io/eozilla) with
[Apache Airflow](https://airflow.apache.org/). Installing the package makes three
plugins available by name:

| Plugin | Used by | Purpose |
|--------|---------|---------|
| `airflow` | Wraptile | [Serve Airflow DAGs](service.md) through the OGC API - Processes |
| `airflow-dag` | Appligator | [Generate DAG files](generators.md) from a process registry |
| `airflow-image` | Appligator | [Build the image](generators.md#build-the-docker-image) that runs the DAG tasks |

## Installation

```bash
pip install eozilla-airflow
```

Version 0.5 is not published yet. Until then, use a
[development checkout](https://github.com/eo-tools/eozilla-airflow#development).
To try all plugins locally, follow the
[demo guide](https://github.com/eo-tools/eozilla-airflow/tree/main/demo).

The package contains the Airflow API client. It does not install Airflow itself.

## Migrating from Eozilla 0.4

The Airflow code was part of the `appligator` and `wraptile` packages before.

| Before | Now |
|--------|-----|
| `appligator <registry>` | `appligator generate airflow-dag <registry>` |
| `appligator generate airflow <registry>` | `appligator generate airflow-dag <registry>` |
| `--no-skip-build` | `appligator generate airflow-image <registry>` |
| `skip_build` in a config file | Remove it. It is rejected as an unknown setting. |
| `wraptile run -- wraptile.services.airflow:service` | `wraptile run -- airflow` |
| `appligator.airflow` | `eozilla_airflow.generators` |
| `AirflowGenerator`, `AirflowConfig` | `AirflowDagGenerator`, `AirflowDagConfig` |
| `wraptile.services.airflow` | `eozilla_airflow.service` |

DAG files are written to `dags` in the working directory unless you set
`--dags-folder`. The image build no longer looks for Eozilla packages in the
working directory. Pass them with `--local-package`.
