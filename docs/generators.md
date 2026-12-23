---
icon: lucide/workflow
---

# Generating DAGs and images

The Appligator plugins in this package turn the workflows of a
[Procodile](https://eozilla.github.io/eozilla/procodile/) `ProcessRegistry` into
Airflow DAG files and a Docker image. Each workflow step runs as a
`KubernetesPodOperator` task in that image.

!!! warning

    A local Airflow starts these pods in the current context of your kubeconfig.
    Check `kubectl config current-context` before running generated DAGs.

## Generate DAG files

Pass an installed registry name or a `module.path:attribute` reference:

```commandline
appligator generate airflow-dag my_app.processes:registry \
    --dags-folder /path/to/airflow/dags \
    --image-name myrepo/myimage:latest
```

This writes one DAG file per process. The file name defaults to
`<process_id>.py`; use `--dag-name` to override it. With multiple processes and a
custom name, each file gets a `<dag-name>_<process_id>.py` suffix.
Run `appligator generate airflow-dag --help` for all options.

## Build the Docker image

`airflow-image` builds one image for all processes in the registry. It requires
Docker and is meant for development and testing:

```commandline
appligator generate airflow-image my_app.processes:registry \
    --image-name myrepo/myimage:latest \
    --local-package .
```

The image contains `gavicore`, `procodile`, and the packages you add:

* `--local-package`: Directory of a Python package to copy and install.
  A directory named `gavicore` or `procodile` replaces the published package.
* `--requirement`: Additional pip requirement, such as `my-package>=1.0`.

Processes defined in a single top-level module, such as `processes:registry`, are
copied into the image. Processes inside a package need that package to be
installed with one of the options above.

The build context is written to `image` in the working directory, which is
**deleted and recreated** on every run.

For production, [generate a Dockerfile](dockerfile.md) and build the image
yourself.

## Kubernetes configuration

The `airflow-dag` generator forwards several Kubernetes settings to every generated
`KubernetesPodOperator` task.

### Resource requests and limits

```commandline
appligator generate airflow-dag my_app.processes:registry \
    --image-name myrepo/myimage:latest \
    --cpu-request 500m --memory-request 1Gi \
    --cpu-limit 2 --memory-limit 4Gi
```

### Secrets

Inject Kubernetes secrets as environment variables into every pod.
The flag is repeatable:

```commandline
appligator generate airflow-dag my_app.processes:registry \
    --image-name myrepo/myimage:latest \
    --secret-name app-credentials \
    --secret-name other-secret
```

### Persistent Volume Claims

Mount a PVC into every pod using `name:claim_name:mount_path`. Repeatable:

```commandline
appligator generate airflow-dag my_app.processes:registry \
    --image-name myrepo/myimage:latest \
    --pvc-mount output:my-output-pvc:/mnt/output
```

### ConfigMaps

Mount a ConfigMap using `name:config_map_name:mount_path` or
`name:config_map_name:mount_path:sub_path`. Repeatable:

```commandline
appligator generate airflow-dag my_app.processes:registry \
    --image-name myrepo/myimage:latest \
    --config-map-mount settings:app-settings:/app/settings.yaml:settings.yaml
```

### Node selector

Pin every pod to a specific node pool using `key=value` pairs. Repeatable:

```commandline
appligator generate airflow-dag my_app.processes:registry \
    --image-name myrepo/myimage:latest \
    --node-selector pool=airflow-workers-big
```

### Tolerations

Add Kubernetes tolerations to every pod using the format
`key:operator[:value[:effect]]`. Repeatable:

```commandline
appligator generate airflow-dag my_app.processes:registry \
    --image-name myrepo/myimage:latest \
    --toleration airflow/component:Equal:worker:NoSchedule
```

---

## Using a config file

For repeated or production runs it is more practical to keep all options in a
versioned YAML file rather than spelling them out on the command line every time.

Create an `appligator-config.yaml` next to your workflow code:

```yaml
dags_folder: dags
image_name: myrepo/myimage:latest
dag_name: my_workflow

secret_names:
  - app-credentials

cpu_request: 500m
memory_request: 1Gi
cpu_limit: "1"
memory_limit: 2Gi

pvc_mounts:
  - name: output
    claim_name: output-pvc
    mount_path: /mnt/output

config_map_mounts:
  - name: app-settings
    config_map_name: app-settings
    mount_path: /opt/pixi/app_settings.yaml
    sub_path: app_settings.yaml   # omit to mount the whole ConfigMap as a directory

node_selector:
  pool: airflow-workers-big

tolerations:
  - key: airflow/component
    operator: Equal
    value: worker
    effect: NoSchedule
```

Then run:

```commandline
appligator generate airflow-dag my_app.processes:registry --config-file appligator-config.yaml
```

Any flag supplied explicitly on the command line overrides the corresponding
value from the file:

```commandline
appligator generate airflow-dag my_app.processes:registry \
    --config-file appligator-config.yaml \
    --image-name myrepo/myimage:dev
```

All fields in the config file are optional. An empty file (or a file
containing only `{}`) is valid and simply means "no defaults".

The `airflow-image` generator has its own settings and needs a separate file.

In Python, construct an `AirflowDagConfig` from `eozilla_airflow.generators`
or pass its class to `appligator.config.load_config(path, AirflowDagConfig)`.
Pass the resulting model to `AirflowDagGenerator().generate(registry, config)`.
