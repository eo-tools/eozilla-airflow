#  Copyright (c) 2025-2026 by the Eozilla team and contributors
#  Permissions are hereby granted under the terms of the Apache 2.0 License:
#  https://opensource.org/license/apache-2-0.

import subprocess
from pathlib import Path

import pytest

from eozilla_airflow.generators.gen_image import gen_image
from procodile import ProcessRegistry


@pytest.fixture
def docker_calls(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    calls: list[list[str]] = []
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("shutil.which", lambda name: f"/bin/{name}")
    monkeypatch.setattr(
        subprocess, "check_call", lambda args, **kwargs: calls.append(args)
    )
    return calls


@pytest.fixture
def registry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ProcessRegistry:
    """Two processes, one of them defined by a main function without steps."""
    for name in ("first", "second"):
        (tmp_path / f"image_test_{name}.py").write_text(
            f"def {name}(value: int) -> int:\n    return value\n", encoding="utf-8"
        )
    monkeypatch.syspath_prepend(str(tmp_path))
    import image_test_first
    import image_test_second

    registry = ProcessRegistry()
    registry.main(id="first")(image_test_first.first)
    registry.main(id="second")(image_test_second.second)
    return registry


def make_package(path: Path) -> Path:
    path.mkdir(parents=True)
    (path / "pyproject.toml").write_text("", encoding="utf-8")
    (path / ".git").mkdir()
    return path


def test_builds_one_image_for_all_processes(registry, docker_calls):
    assert gen_image(registry, image_name="repo/image:v1") == "repo/image:v1"
    assert docker_calls == [["/bin/docker", "build", "-t", "repo/image:v1", "."]]
    assert {path.name for path in Path("image").iterdir()} == {
        "Dockerfile",
        "run_step.py",
        "image_test_first.py",
        "image_test_second.py",
    }
    assert "pip install gavicore procodile\n" in Path("image/Dockerfile").read_text()


def test_installs_packages(registry, docker_calls, tmp_path):
    gavicore = make_package(tmp_path / "eozilla" / "gavicore")
    gen_image(
        registry,
        image_name="image",
        local_packages=[gavicore],
        requirements=["example>=1.0"],
    )
    # The local package replaces the published one; specifiers are shell-quoted.
    assert (
        "pip install procodile 'example>=1.0' ./packages/gavicore\n"
        in Path("image/Dockerfile").read_text()
    )
    assert Path("image/packages/gavicore/pyproject.toml").is_file()
    assert not Path("image/packages/gavicore/.git").exists()


def test_local_package_may_contain_the_build_context(
    registry, docker_calls, tmp_path, monkeypatch
):
    monkeypatch.chdir(make_package(tmp_path / "app"))
    gen_image(registry, image_name="image", local_packages=[Path(".")])
    assert Path("image/packages/app/pyproject.toml").is_file()
    assert not Path("image/packages/app/image").exists()


def test_does_not_copy_modules_of_packages(docker_calls):
    from wraptile.services.local.testing import service

    gen_image(service.process_registry, image_name="image")
    assert not Path("image/testing.py").exists()


@pytest.mark.parametrize(
    "image_name, packages, message",
    [
        ("bad name", [], "Invalid image name"),
        ("image", ["missing"], "Local package directory not found"),
        ("image", ["a/pkg", "b/pkg"], "Duplicate local package name"),
    ],
)
def test_invalid_arguments_keep_existing_output(
    registry, docker_calls, image_name, packages, message
):
    for name in ("a/pkg", "b/pkg"):
        make_package(Path(name))
    Path("image").mkdir()
    Path("image/keep").touch()
    with pytest.raises(ValueError, match=message):
        gen_image(
            registry,
            image_name=image_name,
            local_packages=[Path(package) for package in packages],
        )
    assert Path("image/keep").exists()
    assert not docker_calls


def test_requires_docker(registry, docker_calls, monkeypatch):
    monkeypatch.setattr("shutil.which", lambda name: None)
    with pytest.raises(RuntimeError, match="docker not found"):
        gen_image(registry, image_name="image")
