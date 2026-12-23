#  Copyright (c) 2025-2026 by the Eozilla team and contributors
#  Permissions are hereby granted under the terms of the Apache 2.0 License:
#  https://opensource.org/license/apache-2-0.

import importlib
import inspect
import re
import shlex
import shutil
import subprocess
from collections.abc import Sequence
from pathlib import Path

from procodile import ProcessRegistry

RUNTIME_PACKAGES = ("gavicore", "procodile")
"""Eozilla packages needed to run workflow steps in the image."""

_IGNORED_NAMES = shutil.ignore_patterns(
    ".*", "__pycache__", "node_modules", "*.egg-info"
)


def gen_image(
    registry: ProcessRegistry,
    *,
    image_name: str,
    local_packages: Sequence[Path] = (),
    requirements: Sequence[str] = (),
    output_dir: Path = Path("image"),
) -> str:
    """
    Build one Docker image that can run the steps of all processes in `registry`.

    NOTE:
    This function is a temporary convenience used to quickly produce a Docker image
    for development and testing purposes. For production, build and manage your
    images yourself, for example with
    `eozilla_airflow.generators.gen_dockerfile.generate`.

    The image contains `run_step.py`, `gavicore`, `procodile`, the given packages,
    and the source files of top-level modules that define processes. Modules inside
    a package are not copied, so their package must be installed through
    `local_packages` or `requirements`.

    Args:
        registry: The processes to run in the image.
        image_name: Name and optional tag of the image.
        local_packages: Directories of Python packages to copy and install. A
            directory named like a package in `RUNTIME_PACKAGES` replaces the
            published package.
        requirements: Additional pip requirements to install.
        output_dir: Docker build context. Recreated from scratch on every call.

    Returns:
        The image name.
    """
    if not re.fullmatch(r"[a-zA-Z0-9._/:-]+", image_name):
        raise ValueError("Invalid image name")

    package_dirs: dict[str, Path] = {}
    for path in local_packages:
        package_dir = path.resolve()
        if not package_dir.is_dir():
            raise ValueError(f"Local package directory not found: {path}")
        if package_dir.name in package_dirs:
            raise ValueError(f"Duplicate local package name: {package_dir.name}")
        package_dirs[package_dir.name] = package_dir

    # noinspection PyDeprecation
    docker_path = shutil.which("docker")
    if docker_path is None:
        raise RuntimeError("docker not found")

    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True)

    from . import run_step

    shutil.copy(Path(run_step.__file__), output_dir / "run_step.py")

    for module_name in sorted(_get_module_names(registry)):
        if "." not in module_name:
            source = Path(inspect.getfile(importlib.import_module(module_name)))
            shutil.copy(source, output_dir / source.name)

    context_dir = output_dir.resolve()

    def ignore(directory: str, names: list[str]) -> set[str]:
        # The build context may be located inside a local package.
        return _IGNORED_NAMES(directory, names) | {
            name for name in names if Path(directory, name) == context_dir
        }

    for name, package_dir in package_dirs.items():
        shutil.copytree(package_dir, output_dir / "packages" / name, ignore=ignore)

    dockerfile = output_dir / "Dockerfile"
    dockerfile.write_text(
        _render_dockerfile(list(package_dirs), requirements), encoding="utf-8"
    )

    subprocess.check_call(  # noqa: S603
        [docker_path, "build", "-t", image_name, "."], cwd=output_dir, shell=False
    )

    return image_name


def _get_module_names(registry: ProcessRegistry) -> set[str]:
    module_names: set[str] = set()
    for workflow in registry.workflows().values():
        steps = workflow.registry
        processes = [
            *steps.main.values(),
            *(entry["step"] for entry in steps.steps.values()),
        ]
        module_names.update(process.function.__module__ for process in processes)
    return module_names


def _render_dockerfile(local_names: Sequence[str], requirements: Sequence[str]) -> str:
    install_args = [
        *(name for name in RUNTIME_PACKAGES if name not in local_names),
        *requirements,
        *(f"./packages/{name}" for name in local_names),
    ]
    lines = [
        "FROM python:3.11-slim",
        "",
        "WORKDIR /app",
        "",
        "RUN pip install apache-airflow-providers-cncf-kubernetes xarray",
        "",
        "COPY . .",
        f"RUN rm Dockerfile && pip install {shlex.join(install_args)}",
    ]
    return "\n".join(lines) + "\n"
