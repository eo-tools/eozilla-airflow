# Eozilla 🦖 - Airflow

Airflow-specific extensions for Eozilla. Installing `eozilla-airflow` adds

- the `airflow` service to Wraptile: `wraptile run -- airflow`
- the `airflow-dag` and `airflow-image` generators to Appligator:
  `appligator generate airflow-dag my_app.processes:registry`

See the [documentation](https://eo-tools.github.io/eozilla-airflow) for details
and the [demo](https://github.com/eo-tools/eozilla-airflow/tree/main/demo) for a
local Airflow instance with example DAGs.

## Development

Check out [Eozilla](https://github.com/eozilla/eozilla) at `../eozilla`,
alongside this repository, using a branch that provides the 0.5 development
packages. Pixi installs Appligator, Gavicore, Procodile, and Wraptile from
that checkout in editable mode.

CI checks out the tip of the branch selected by the `EOZILLA_BRANCH` GitHub
Actions repository variable, which defaults to `main`. PyPI publishing builds
the package independently of that checkout.

From this directory, run `pixi install`, then

- `pixi run format`,
- `pixi run checks`,
- `pixi run tests`

before pushing your changes.
