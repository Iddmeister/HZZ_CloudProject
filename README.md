# Higgs Boson Rediscovery using Docker and Kubernetes

A distributed analysis of ATLAS Open Data for the Higgs boson rediscovery.

The data files are split into chunks which are queued using RabbitMQ and run in parallel using many worker containers
The results plot can be accessed through a web server on localhost:5000 and is regenerated when viewed.


## Prerequisites

- Docker (Docker Desktop is fine)
- For Kubernetes: [`kubectl`](https://kubernetes.io/docs/tasks/tools/) and [`kind`](https://kind.sigs.k8s.io/)

## Run with Docker Compose

```bash
mkdir -p results/output
docker compose build
docker compose up
```

- Web page: http://localhost:5000
- RabbitMQ management UI: http://localhost:15672 (default login `guest` / `guest`)

Stop with `docker compose down`. Results stay in `./results`.


## Run on Kubernetes with kind

Build the required images

```bash
docker image build -t hzz-manager manager/.
docker image build -t hzz-worker worker/.
docker image build -t hzz-plotter plotter/.
```

Create the cluster using kind

Edit `kind-config.yaml` first
set every `hostPath` to the **absolute path of your local
`results` folder**. The results will appear in this directory

```bash
kind create cluster --config kind-config.yaml
kind load docker-image hzz-manager:latest hzz-worker:latest hzz-plotter:latest
```

Apply manifest

```bash
kubectl apply -f hzz-project-kind.yaml
```

- Web page: http://localhost:5000
- RabbitMQ management UI: http://localhost:15672 (default login `guest` / `guest`)

Scale the worker deployment

```bash
kubectl scale deployment/worker --replicas=NUM_WORKERS -n hzz-project
```