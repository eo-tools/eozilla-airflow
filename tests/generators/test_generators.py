#  Copyright (c) 2025-2026 by the Eozilla team and contributors
#  Permissions are hereby granted under the terms of the Apache 2.0 License:
#  https://opensource.org/license/apache-2-0.

import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import pytest
from rich.text import Text
from typer.testing import CliRunner

from appligator.cli import cli
from eozilla_airflow.generators import (
    AirflowDagConfig,
    AirflowDagGenerator,
    AirflowImageConfig,
)
from eozilla_airflow.generators.config import DEFAULT_IMAGE_NAME
from procodile import ProcessRegistry

runner = CliRunner()


@pytest.fixture
def registry() -> ProcessRegistry:
    registry = ProcessRegistry()

    @registry.main(id="example")
    def example(value: int) -> int:
        return value

    return registry


def test_generators_are_listed():
    result = runner.invoke(cli, ["generate", "--help"])
    assert result.exit_code == 0, result.exception
    listing = Text.from_ansi(result.output).plain
    assert "airflow-dag" in listing
    assert "Generate Airflow 3+ DAGs from the given process registry." in listing
    assert "airflow-image" in listing


@pytest.mark.parametrize(
    "name, option, other_option",
    [
        ("airflow-dag", "--dags-folder", "--local-package"),
        ("airflow-image", "--local-package", "--dags-folder"),
    ],
)
def test_help_shows_only_own_options(name: str, option: str, other_option: str):
    result = runner.invoke(cli, ["generate", name, "--help"])
    assert result.exit_code == 0, result.exception
    help_text = Text.from_ansi(result.output).plain
    assert option in help_text
    assert other_option not in help_text


def test_generators_share_the_default_image_name():
    assert AirflowDagConfig().image_name == DEFAULT_IMAGE_NAME
    assert AirflowImageConfig().image_name == DEFAULT_IMAGE_NAME


def test_dag_generator_with_typed_config(tmp_path: Path, registry: ProcessRegistry):
    config = AirflowDagConfig(
        dags_folder=tmp_path / "dags",
        image_name="example:typed",
        dag_name="typed_dag",
        secret_names=["typed-secret"],
        cpu_request="500m",
    )
    AirflowDagGenerator().generate(registry, config=config)
    source = (config.dags_folder / "typed_dag.py").read_text(encoding="utf-8")
    assert 'image="example:typed"' in source
    assert "typed-secret" in source
    assert "500m" in source


def test_dag_generator_defaults(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, registry: ProcessRegistry
):
    monkeypatch.chdir(tmp_path)
    with (
        patch.object(ProcessRegistry, "resolve_reference", return_value=registry),
        patch("eozilla_airflow.generators.gen_image.gen_image") as gen_image,
    ):
        result = runner.invoke(
            cli, ["generate", "airflow-dag", "example", "--image-name", ""]
        )
    assert result.exit_code == 0, result.exception
    gen_image.assert_not_called()
    source = (tmp_path / "dags" / "example.py").read_text(encoding="utf-8")
    assert f'image="{DEFAULT_IMAGE_NAME}"' in source


def test_image_generator_passes_options(tmp_path: Path, registry: ProcessRegistry):
    config_file = tmp_path / "image.yaml"
    config_file.write_text(
        "image_name: from-file:1\nrequirements: [xarray]\n", encoding="utf-8"
    )
    with (
        patch.object(ProcessRegistry, "resolve_reference", return_value=registry),
        patch("eozilla_airflow.generators.gen_image.gen_image") as gen_image,
    ):
        result = runner.invoke(
            cli,
            [
                "generate",
                "airflow-image",
                "example",
                "--config-file",
                str(config_file),
                "--local-package",
                str(tmp_path),
            ],
        )
    assert result.exit_code == 0, result.exception
    gen_image.assert_called_once_with(
        registry,
        image_name="from-file:1",
        local_packages=[tmp_path],
        requirements=["xarray"],
    )


class DagOptionsTest(TestCase):
    def test_run(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(
                cli,
                [
                    "generate",
                    "airflow-dag",
                    "wraptile.services.local.testing:service.process_registry",
                    "--dags-folder",
                    tmpdir,
                ],
            )
            self.assertEqual(0, result.exit_code, msg=result.output)
            files = Path(tmpdir).glob("*.py")
            self.assertTrue(len(list(files)) >= 5)

    def test_pvc_mount_appears_in_generated_dag(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(
                cli,
                [
                    "generate",
                    "airflow-dag",
                    "wraptile.services.local.testing:service.process_registry",
                    "--dags-folder",
                    tmpdir,
                    "--pvc-mount",
                    "my-vol:my-pvc:/mnt/data",
                ],
            )
            self.assertEqual(0, result.exit_code, msg=result.output)
            dag_files = list(Path(tmpdir).glob("*.py"))
            self.assertTrue(len(dag_files) >= 1)
            content = dag_files[0].read_text(encoding="utf-8")
            self.assertIn(
                "persistent_volume_claim=k8s.V1PersistentVolumeClaimVolumeSource(",
                content,
            )
            self.assertIn(
                'k8s.V1VolumeMount(name="my-vol", mount_path="/mnt/data")', content
            )

    def test_config_map_mount_appears_in_generated_dag(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(
                cli,
                [
                    "generate",
                    "airflow-dag",
                    "wraptile.services.local.testing:service.process_registry",
                    "--dags-folder",
                    tmpdir,
                    "--config-map-mount",
                    "my-cm:app-config:/etc/config",
                ],
            )
            self.assertEqual(0, result.exit_code, msg=result.output)
            dag_files = list(Path(tmpdir).glob("*.py"))
            content = dag_files[0].read_text(encoding="utf-8")
            self.assertIn(
                'config_map=k8s.V1ConfigMapVolumeSource(name="app-config")', content
            )
            self.assertIn(
                'k8s.V1VolumeMount(name="my-cm", mount_path="/etc/config")', content
            )
            self.assertNotIn("sub_path", content)

    def test_config_map_mount_with_sub_path_appears_in_generated_dag(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(
                cli,
                [
                    "generate",
                    "airflow-dag",
                    "wraptile.services.local.testing:service.process_registry",
                    "--dags-folder",
                    tmpdir,
                    "--config-map-mount",
                    "settings:app-config:/app/settings.yaml:settings.yaml",
                ],
            )
            self.assertEqual(0, result.exit_code, msg=result.output)
            dag_files = list(Path(tmpdir).glob("*.py"))
            content = dag_files[0].read_text(encoding="utf-8")
            self.assertIn('sub_path="settings.yaml"', content)

    def test_invalid_pvc_mount_format_exits_with_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(
                cli,
                [
                    "generate",
                    "airflow-dag",
                    "wraptile.services.local.testing:service.process_registry",
                    "--dags-folder",
                    tmpdir,
                    "--pvc-mount",
                    "only-two-parts:missing-mount-path",
                ],
            )
            self.assertEqual(1, result.exit_code)
            self.assertIn(
                "--pvc-mount must be name:claim_name:mount_path", result.output
            )

    def test_invalid_config_map_mount_format_exits_with_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(
                cli,
                [
                    "generate",
                    "airflow-dag",
                    "wraptile.services.local.testing:service.process_registry",
                    "--dags-folder",
                    tmpdir,
                    "--config-map-mount",
                    "only-one-part",
                ],
            )
            self.assertEqual(1, result.exit_code)
            self.assertIn("--config-map-mount must be", result.output)

    def test_dag_name_with_multiple_processes_uses_suffix(self):
        """Exercises the multi + dag_name branch: file_stem = f"{dag_name}_{process_id}"."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(
                cli,
                [
                    # registry has multiple processes so multi=True
                    "generate",
                    "airflow-dag",
                    "wraptile.services.local.testing:service.process_registry",
                    "--dags-folder",
                    tmpdir,
                    "--dag-name",
                    "mydag",
                ],
            )
            self.assertEqual(0, result.exit_code, msg=result.output)
            stems = [f.stem for f in Path(tmpdir).glob("*.py")]
            # every file should be prefixed with the dag_name
            self.assertTrue(all(s.startswith("mydag_") for s in stems), stems)

    def test_config_file_values_used(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg = Path(tmpdir) / "appligator-config.yaml"
            cfg.write_text(
                "secret_names:\n  - from-file-secret\n"
                "pvc_mounts:\n"
                "  - name: file-vol\n"
                "    claim_name: file-pvc\n"
                "    mount_path: /mnt/file\n",
                encoding="utf-8",
            )
            result = runner.invoke(
                cli,
                [
                    "generate",
                    "airflow-dag",
                    "wraptile.services.local.testing:service.process_registry",
                    "--dags-folder",
                    tmpdir,
                    "--config-file",
                    str(cfg),
                ],
            )
            self.assertEqual(0, result.exit_code, msg=result.output)
            dag_files = list(Path(tmpdir).glob("*.py"))
            content = dag_files[0].read_text(encoding="utf-8")
            self.assertIn("from-file-secret", content)
            self.assertIn('claim_name="file-pvc"', content)

    def test_config_map_mount_from_config_file(self):
        """Exercises the cfg.config_map_mounts fallback in effective_config_map_mounts."""
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg = Path(tmpdir) / "appligator-config.yaml"
            cfg.write_text(
                "config_map_mounts:\n"
                "  - name: file-cm\n"
                "    config_map_name: file-config\n"
                "    mount_path: /etc/file-config\n",
                encoding="utf-8",
            )
            result = runner.invoke(
                cli,
                [
                    "generate",
                    "airflow-dag",
                    "wraptile.services.local.testing:service.process_registry",
                    "--dags-folder",
                    tmpdir,
                    "--config-file",
                    str(cfg),
                ],
            )
            self.assertEqual(0, result.exit_code, msg=result.output)
            content = list(Path(tmpdir).glob("*.py"))[0].read_text(encoding="utf-8")
            self.assertIn(
                'config_map=k8s.V1ConfigMapVolumeSource(name="file-config")', content
            )

    def test_cli_flag_overrides_config_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg = Path(tmpdir) / "appligator-config.yaml"
            cfg.write_text("secret_names:\n  - file-secret\n", encoding="utf-8")
            result = runner.invoke(
                cli,
                [
                    "generate",
                    "airflow-dag",
                    "wraptile.services.local.testing:service.process_registry",
                    "--dags-folder",
                    tmpdir,
                    "--config-file",
                    str(cfg),
                    "--secret-name",
                    "cli-secret",
                ],
            )
            self.assertEqual(0, result.exit_code, msg=result.output)
            dag_files = list(Path(tmpdir).glob("*.py"))
            content = dag_files[0].read_text(encoding="utf-8")
            self.assertIn("cli-secret", content)
            self.assertNotIn("file-secret", content)

    def test_node_selector_appears_in_generated_dag(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(
                cli,
                [
                    "generate",
                    "airflow-dag",
                    "wraptile.services.local.testing:service.process_registry",
                    "--dags-folder",
                    tmpdir,
                    "--node-selector",
                    "pool=airflow-workers-big",
                ],
            )
            self.assertEqual(0, result.exit_code, msg=result.output)
            content = list(Path(tmpdir).glob("*.py"))[0].read_text(encoding="utf-8")
            self.assertIn('_node_selector = {"pool": "airflow-workers-big"}', content)
            self.assertIn("node_selector=_node_selector", content)

    def test_invalid_node_selector_format_exits_with_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(
                cli,
                [
                    "generate",
                    "airflow-dag",
                    "wraptile.services.local.testing:service.process_registry",
                    "--dags-folder",
                    tmpdir,
                    "--node-selector",
                    "no-equals-sign",
                ],
            )
            self.assertEqual(1, result.exit_code)
            self.assertIn("--node-selector must be key=value", result.output)

    def test_toleration_appears_in_generated_dag(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(
                cli,
                [
                    "generate",
                    "airflow-dag",
                    "wraptile.services.local.testing:service.process_registry",
                    "--dags-folder",
                    tmpdir,
                    "--toleration",
                    "airflow/component:Equal:worker:NoSchedule",
                ],
            )
            self.assertEqual(0, result.exit_code, msg=result.output)
            content = list(Path(tmpdir).glob("*.py"))[0].read_text(encoding="utf-8")
            self.assertIn("_tolerations = [", content)
            self.assertIn('key="airflow/component"', content)
            self.assertIn("tolerations=_tolerations", content)

    def test_invalid_toleration_format_exits_with_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(
                cli,
                [
                    "generate",
                    "airflow-dag",
                    "wraptile.services.local.testing:service.process_registry",
                    "--dags-folder",
                    tmpdir,
                    "--toleration",
                    "justkey",
                ],
            )
            self.assertEqual(1, result.exit_code)
            self.assertIn("--toleration must be key:operator", result.output)
