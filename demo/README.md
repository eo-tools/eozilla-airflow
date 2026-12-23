# Eozilla Airflow Demo

Testing Airflow DAGs with Eozilla's Cuiman client and Wraptile server. 

## Setup

This setup creates a minimal local Airflow development environment 
using [pixi](https://pixi.sh).
All Airflow configuration is local, namely in `./.airflow`, 
see `AIRFLOW_HOME` variable in `pyproject.toml`.

Windows users: this setup has been successfully tested with 
[WSL2](https://learn.microsoft.com/de-de/windows/wsl/) 2.4.11 
using Ubuntu 24.04.2 LTS. Airflow has no official Windows support. 

```bash
cd projects
git clone https://github.com/eozilla/eozilla.git
git clone https://github.com/eo-tools/eozilla-airflow.git
cd eozilla-airflow/demo
```

```bash
pixi install
```

## Code

```bash
pixi shell
```

Given that [VS Code](https://code.visualstudio.com/download) is installed 

```bash
code .
```

WSL users, see [VS Code with WSL](https://learn.microsoft.com/en-us/windows/wsl/tutorials/wsl-vscode).

## Develop

```bash
pixi run format
pixi run test
pixi run check
pixi run typecheck
```

## Run Airflow

Run all Airflow services at once:

```bash
pixi run airflow standalone
```

Or run each Airflow service individually:

```bash
pixi run airflow db migrate
pixi run airflow dag-processor
pixi run airflow scheduler
pixi run airflow api-server
```

The Airflow API Server runs at URL http://localhost:8080. To find login credentials, 
search for the log entry `Simple auth manager | Password for user 'admin'`.

If you forgot the username/password, you can look it up in 
`.airflow/simple_auth_manager_passwords.json.generated`.
You can safely delete the file to force creation of a new password.

## Run Wraptile

With Airflow running, start the Wraptile server in a second terminal, also in
the `demo` directory:

```bash
pixi run wraptile run --port 8008 -- airflow --airflow-password=<password>
```

List the demo DAGs as processes and run one in a third terminal:

```bash
curl http://localhost:8008/processes
curl -X POST -H "Content-Type: application/json" \
    -d '{"inputs": {"min_val": 0, "max_val": 20}}' \
    http://localhost:8008/processes/primes_between/execution
```

The response contains a `jobID`. Use it to get the status and the results:

```bash
curl http://localhost:8008/jobs/<jobID>
curl http://localhost:8008/jobs/<jobID>/results
```

## Try the generators

Run these commands in the repository root after `pixi install` there. Version 0.5
of the Eozilla packages is not published yet, so the image needs the local ones:

```bash
pixi run appligator generate airflow-dag \
    wraptile.services.local.testing:service.process_registry \
    --dags-folder generated-dags --image-name eozilla-demo:v1

pixi run appligator generate airflow-image \
    wraptile.services.local.testing:service.process_registry \
    --image-name eozilla-demo:v1 \
    --local-package ../eozilla/gavicore \
    --local-package ../eozilla/procodile \
    --local-package ../eozilla/wraptile
```

Run one step in the image without Airflow or Kubernetes:

```bash
docker run --rm --entrypoint sh eozilla-demo:v1 -c \
    "python /app/run_step.py '{\"func_module\": \"wraptile.services.local.testing\", \"func_qualname\": \"primes_between\", \"inputs\": {\"min_val\": 0, \"max_val\": 20}}' && cat /airflow/xcom/return.json"
```

> **Warning:** Generated DAGs start Kubernetes pods. A local Airflow uses the
> current context of your kubeconfig. Check `kubectl config current-context`
> before copying generated DAGs to `demo/dags`.
