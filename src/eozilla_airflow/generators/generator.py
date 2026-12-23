#  Copyright (c) 2025-2026 by the Eozilla team and contributors
#  Permissions are hereby granted under the terms of the Apache 2.0 License:
#  https://opensource.org/license/apache-2-0.

import datetime

from appligator import Generator
from procodile import ProcessRegistry

from .config import AirflowDagConfig, AirflowImageConfig
from .models import ResourceRequirements


class AirflowDagGenerator(Generator[AirflowDagConfig]):
    """
    Generate Airflow 3+ DAGs from the given process registry.

    WARNING: This generator is under development and subject to change anytime.

    Writes one DAG file per registry process to `--dags-folder`. The DAG tasks run
    in the container image given by `--image-name`, which this generator does not
    build. Use the `airflow-image` generator or your own build for that.
    """

    config_type = AirflowDagConfig

    def generate(self, registry: ProcessRegistry, /, config: AirflowDagConfig) -> None:
        """Write one DAG file for each process of the resolved registry."""
        from eozilla_airflow import __version__

        from .gen_workflow_dag import gen_workflow_dag

        resource_values = {
            "cpu_request": config.cpu_request,
            "memory_request": config.memory_request,
            "cpu_limit": config.cpu_limit,
            "memory_limit": config.memory_limit,
        }
        resources = (
            ResourceRequirements(**resource_values)
            if any(resource_values.values())
            else None
        )

        config.dags_folder.mkdir(exist_ok=True)
        multi = len(registry) > 1
        for process_id in registry:
            file_stem = config.dag_name or process_id
            if config.dag_name and multi:
                file_stem = f"{config.dag_name}_{process_id}"
            dag_code = gen_workflow_dag(
                dag_id=process_id,
                registry=registry.get_workflow(process_id).registry,
                image=config.image_name,
                env_from_secrets=config.secret_names or None,
                resources=resources,
                pvc_mounts=config.pvc_mounts or None,
                config_map_mounts=config.config_map_mounts or None,
                node_selector=config.node_selector or None,
                tolerations=config.tolerations or None,
            )
            dag_file = config.dags_folder / f"{file_stem}.py"
            with dag_file.open("w", encoding="utf-8") as stream:
                stream.write(
                    f"# WARNING - THIS IS GENERATED CODE\n"
                    f"#   Generator: Eozilla Airflow v{__version__}\n"
                    f"#        Date: {datetime.datetime.now().isoformat()}\n"
                    f"\n"
                    f"{dag_code}"
                )


class AirflowImageGenerator(Generator[AirflowImageConfig]):
    """
    Build the Docker image that runs the tasks of generated Airflow DAGs.

    WARNING: This generator is a convenience for development and testing.

    Builds one image for all processes in the registry and requires Docker.
    Use `--local-package` or `--requirement` to install the package that
    contains your processes.
    """

    config_type = AirflowImageConfig

    def generate(
        self, registry: ProcessRegistry, /, config: AirflowImageConfig
    ) -> None:
        """Build one image for all processes of the resolved registry."""
        from .gen_image import gen_image

        gen_image(
            registry,
            image_name=config.image_name,
            local_packages=config.local_packages,
            requirements=config.requirements,
        )


dag_generator = AirflowDagGenerator()
"""The `airflow-dag` generator registered with Appligator."""

image_generator = AirflowImageGenerator()
"""The `airflow-image` generator registered with Appligator."""
