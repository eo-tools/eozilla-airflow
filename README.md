# Eozilla 🦖 - Airflow

Airflow-specific extensions for Eozilla

## Development

Check out [Eozilla](https://github.com/eo-tools/eozilla) at `../eozilla`,
alongside this repository, using a branch that provides the 0.5 development
packages. Pixi installs Appligator, Gavicore, Procodile, and Wraptile from
that checkout in editable mode.

CI checks out the tip of the branch selected by the `EOZILLA_BRANCH` GitHub
Actions repository variable, which defaults to `main`. PyPI publishing builds
the Airflow packages independently of that checkout.

From this directory, run `pixi install`, then 

- `pixi run format`,
- `pixi run checks`,
- `pixi run tests`

before pushing your changes.
