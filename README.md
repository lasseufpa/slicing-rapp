# Slicing rApp

The code, helm chart and rApp specification contained in this directory is used to deploy the Slicing rApp. This rApp was based off the [es-demo-rapp](https://github.com/o-ran-sc/nonrtric-plt-rappmanager/tree/master/sample-rapp-generator/es-demo-rapp) from the sample-rapp-generator repository (as template for the rApp package structure) and the [nonrtric-rapp-helloworld-policy](https://github.com/LABORA-INF-UFG/nonrtric-rapp-helloworld-policy) for the initial A1 communication implementation.


The Slicing rApp will be responsible for translating high-level Service Level Agreement (SLA) specifications into A1 policies for automated RAN Slicing enforcement in O-RAN networks. It will communicate with a Large Language Model in order to generate the A1 policies and send them through the A1 interface for the xApp.

## Index

- [Overview](#overview)
- [Architecture and current behavior](#architecture-and-current-behavior)
- [Repository layout](#repository-layout)
- [Prerequisites](#prerequisites)
- [Configuration](#configuration)
- [Build and package](#build-and-package)
- [Installation and lifecycle](#installation-and-lifecycle)
- [Verification](#verification)
- [Troubleshooting](#troubleshooting)

## Overview

This repository contains the Python application, Helm chart, and rApp package
descriptor needed to deploy the Slicing rApp through the OSC Non-RT RIC
rAppManager. The rApp was based on the [es-demo-rapp](https://github.com/o-ran-sc/nonrtric-plt-rappmanager/tree/master/sample-rapp-generator/es-demo-rapp)
package structure and the [nonrtric-rapp-helloworld-policy](https://github.com/LABORA-INF-UFG/nonrtric-rapp-helloworld-policy)
for its initial A1 communication implementation.

The long-term goal is to translate high-level Service Level Agreement (SLA)
specifications into A1 policies for automated RAN slicing enforcement. The
current implementation is a smaller proof of concept: it maintains one policy
instance and periodically changes a randomly generated threshold.

## Architecture and current behavior

At runtime the application follows this flow:

1. The rAppManager deploys the Helm chart in Kubernetes.
2. The container starts `python main.py` from `/app`.
3. The application reads `config.json` and `policy_body.json`.
4. It queries the A1 Policy Management Service (PMS) for available RICs and
	policy types.
5. Every 10 seconds it sends a `PUT` request to the PMS `/policies` endpoint,
	using policy type `20008`, RIC `real-ric1`, and policy instance ID `1`.
6. The literal `XXX` in the policy body is replaced with a new random
	15-digit threshold before each request.

The PMS is reached through the Non-RT RIC gateway. The Near-RT RIC and the
CCC Python xApp are not called directly by this application; the xApp can
consume the resulting policy if it is installed. The rApp does not expose a
working HTTP API despite the chart's generic service template.

This repeated `PUT` is an active control loop. Deploying the rApp can therefore
change policy state in the target PMS, even though no Near-RT RIC xApp is
required for the container to start.

## Repository layout

| Path | Purpose |
| --- | --- |
| `src/main.py` | Application entrypoint and 10-second control loop. |
| `src/config.json` | Local/default PMS and integration configuration used by the image. |
| `src/policy_body.json` | Policy payload template containing the `XXX` threshold placeholder. |
| `src/policy_manager.py` | PMS discovery, policy-type lookup, and policy `GET`/`PUT` operations. |
| `Dockerfile` | Builds the Python 3.10 Alpine runtime image. |
| `rapp-slicing/` | rApp package descriptor, ACM instance, and Helm chart. |
| `rapp-slicing/Artifacts/Deployment/HELM/slicing-rapp-chart/values.yaml` | Image, replica, and chart deployment defaults. |
| `rapp-slicing/Artifacts/Deployment/HELM/slicing-rapp-chart/resources/config/config.json` | Configuration mounted into the deployed pod. |
| `generate.sh` | Packages an rApp directory as a CSAR archive. |
| `rappctl` | Lifecycle wrapper for image build, CSAR upload, priming, instance creation, and deployment. |

## Prerequisites

## Prerequisites

To run this rApp, provide:

- OSC Non-RT RIC with the A1 Policy Management Service (PMS) and rAppManager
	enabled.
- OSC Near-RT RIC with the A1 Mediator if the policy is to affect a RAN.
- A Kubernetes cluster reachable with `kubectl` and a `nonrtric` namespace.
- A container runtime with Docker-compatible `build` and `push` commands.
- A reachable image registry. The default is `10.10.61.41:32000`.
- Helm 3 and `zip` for CSAR generation.
- `curl` for rAppManager API calls and `jq` for reading the created instance ID.

The host running `rappctl` must be able to reach both the image registry and
the rAppManager NodePort. The deployed pod must be able to resolve and reach
the PMS URL configured in the chart ConfigMap.

For complete end-to-end behavior, install the CCC Python xApp that reads the
A1 policy instance created by this rApp. The rApp itself can still start and
update PMS while that xApp is absent.

## Configuration

Before packaging, review both configuration files because the image and the
Helm chart use different copies:

- Edit `src/config.json` for local image execution.
- Edit `rapp-slicing/Artifacts/Deployment/HELM/slicing-rapp-chart/resources/config/config.json`
	for Kubernetes deployment. This file is mounted at `/app/config.json` and
	overrides the copy baked into the image.

At minimum, set `PMS.base_url_pms`, `PMS.ric_to_use`,
`PMS.policy_type_to_use`, and `PMS.policy_id_to_use` for the target
environment. Ensure that the referenced policy type already exists in PMS and
that `policy_body.json` matches that policy type. The current example uses
policy type `20008`, RIC `real-ric1`, and policy ID `1`.

Do not commit real PMS, database, or integration credentials to a shared
repository. The checked-in configuration contains environment-specific values
and should be treated as an example that must be replaced or protected before
redistribution.

## Build and package

The commands below are run from the repository root. Building and pushing the
image writes to the configured registry; CSAR generation writes a local
`rapp-slicing.csar` file.

```bash
# Build and push the image used by the Helm chart.
docker build -t 10.10.61.41:32000/rapp-slicing:1.0 .
docker push 10.10.61.41:32000/rapp-slicing:1.0

# Validate the chart and create the CSAR package.
helm lint rapp-slicing/Artifacts/Deployment/HELM/slicing-rapp-chart
./generate.sh rapp-slicing
```

`generate.sh` packages the contents of `rapp-slicing/` and packages nested
Helm charts before excluding their unpacked source from the archive. Run it
again after changing the descriptor, ACM instance, chart, or mounted
configuration.

## Installation and lifecycle

The recommended workflow is `update` followed by `install`. `update` builds
and pushes the image and creates the CSAR, while `install` uploads and deploys
that package through rAppManager.

This repository includes a simple lifecycle CLI that automates the deploy/undeployment process with the rAppManager component:

```bash
./rappctl install --base-url http://10.10.61.41:30080 --rapp-id rapp-slicing --app-dir rapp-slicing
./rappctl update --base-url http://10.10.61.41:30080 --rapp-id rapp-slicing
./rappctl uninstall --base-url http://10.10.61.41:30080 --rapp-id rapp-slicing
./rappctl upgrade --base-url http://10.10.61.41:30080 --rapp-id rapp-slicing
```

For a first deployment with the default image settings:

```bash
./rappctl update --base-url http://10.10.61.41:30080
./rappctl install --base-url http://10.10.61.41:30080 --wait
```

Use `./rappctl --help` for all options. The base URL can also be supplied with
`RAPP_MANAGER_URL`; when omitted, `rappctl` tries to discover the
`rappmanager-exposed` NodePort in the `nonrtric` namespace and falls back to
`http://10.10.61.41:8080`.

The CLI supports four lifecycle actions:

- `install` builds the CSAR, uploads it, primes the rApp, creates an instance, and deploys it. It aborts if the rApp already exists.
- `uninstall` undeploys and removes the instance, de-primes the rApp, and removes the rApp package.
- `update` builds and pushes the Docker image, then creates the CSAR package. It does not call the rAppManager API.
- `upgrade` runs `update`, then `uninstall`, and finally `install`.

`install`, `uninstall`, and `upgrade` are write operations against
rAppManager. `uninstall` removes the deployed instance and rApp package;
`upgrade` temporarily removes the existing deployment before installing the
new package. Use `--dry-run` first to print the planned API and Docker
commands. The state file `.rappctl-state` records completed phases so an
interrupted operation can resume; do not share it between environments.

The default image is `10.10.61.41:32000/rapp-slicing:1.0`. Override it with `--image-repository`, `--image-tag`, `IMAGE_REPOSITORY`, or `IMAGE_TAG`. Each completed step writes a checkpoint to `.rappctl-state`; rerunning the same action resumes from that checkpoint. If no `--base-url` or `RAPP_MANAGER_URL` is supplied, the CLI will discover the `rappmanager-exposed` service in the `nonrtric` namespace and use its NodePort instead of the default `:8080`. Add `--dry-run` to print API and Docker commands without executing them, or `--wait` to poll the instance until it reaches a stable running state.


## Acknowledgements
This project was based on the [OSC Non-RT RIC Energy Saving rAPP](https://github.com/bmw-ece-ntust/nonrtric-rapp-energysaving). Many thanks to the original authors for their work.

### Citation
```text
Lan, Y., Zhang, H., & Bimo, F. A. (2025). nonrtric-rapp-energysaving (Version 1.0.0) [Computer software]. https://github.com/bmw-ece-ntust/nonrtric-rapp-energysaving
```
