# RAG API on Kubernetes

A small **Retrieval-Augmented Generation (RAG)** API that answers questions about a personal profile. It is packaged with **Docker** and deployed to a local **Kubernetes** cluster with **minikube**. Models run locally through **Ollama**, so there are no API keys and no cloud costs.

```
GET /ask?question=What is my career goal?
→ { "question": "...", "answer": "...", "context_used": ["...", "..."] }
```

## How it works

```mermaid
flowchart LR
    C[API client] -->|GET /ask| T[minikube service tunnel]
    subgraph K8s[minikube cluster]
        S[Service<br/>rag-app-service<br/>NodePort] -->|app: rag-api| P[Pod<br/>FastAPI :8000<br/>ChromaDB]
    end
    T --> S
    P -->|embeddings + chat| O[Ollama on host<br/>:11434]
```

1. **Embed:** at startup, `embed.py` splits `profile.txt` into chunks, embeds them with `nomic-embed-text` and stores them in ChromaDB.
2. **Retrieve:** `/ask` finds the 2 chunks closest to the question.
3. **Augment and generate:** those chunks go into the prompt for `qwen2.5:0.5b`, which writes the answer.

## Tech stack

| Layer | Tool |
|---|---|
| API | FastAPI + Uvicorn |
| Vector store | ChromaDB (persistent, in-container) |
| Embeddings / LLM | Ollama: `nomic-embed-text`, `qwen2.5:0.5b` |
| Container | Docker (`python:3.11-slim`) |
| Orchestration | Kubernetes on minikube: Deployment + NodePort Service |

## Project structure

```
.
├── app.py              # FastAPI app: GET /ask (retrieve → augment → generate)
├── embed.py            # Builds the ChromaDB collection from profile.txt
├── profile.txt         # The knowledge the app answers from
├── Dockerfile          # Image: runs embed.py, then starts the API
├── deployment.yaml     # Kubernetes Deployment (1 replica, OLLAMA_URL env var)
├── service.yaml        # Kubernetes NodePort Service on port 8000
└── docs/               # Beginner study guides (open in a browser)
    ├── Docker_Deployment_Guide.html
    └── Kubernetes_Deployment_Guide.html
```

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (running)
- [Ollama](https://ollama.com/download) running on the host, with the models pulled:
  ```bash
  ollama pull nomic-embed-text
  ollama pull qwen2.5:0.5b
  ```
- For Kubernetes: [minikube](https://minikube.sigs.k8s.io/docs/start/) and [kubectl](https://kubernetes.io/docs/tasks/tools/)

## Run with Docker

```bash
docker build -t rag-app .
docker run --rm -p 8000:8000 -e OLLAMA_URL=http://host.docker.internal:11434 rag-app
```

Then open <http://localhost:8000/ask?question=What%20is%20my%20career%20goal%3F> or the interactive docs at <http://localhost:8000/docs>.

## Run on Kubernetes (minikube)

```bash
# 1. Start the cluster
minikube start

# 2. Build the image and load it into minikube (the Deployment uses imagePullPolicy: Never)
docker build -t rag-app .
minikube image load rag-app

# 3. Deploy
kubectl apply -f deployment.yaml -f service.yaml
kubectl get pods -w          # wait for 1/1 Running

# 4. Open a tunnel to the Service (keep this terminal open)
minikube service rag-app-service --url
```

Call the URL it prints:

```bash
curl "http://127.0.0.1:<PORT>/ask?question=What%20is%20my%20career%20goal%3F"
```

Or skip the tunnel and use `kubectl port-forward service/rag-app-service 8000:8000`.

### Update after a code change

```bash
docker build -t rag-app .
minikube image load rag-app
kubectl rollout restart deployment rag-app-deployment
```

### Clean up

```bash
kubectl delete -f service.yaml -f deployment.yaml
minikube stop        # or: minikube delete
```

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `OLLAMA_URL` | `http://localhost:11434` | Where the app reaches Ollama. Inside a container, use `http://host.docker.internal:11434`. |

To use your own knowledge, edit `profile.txt` (separate chunks with a blank line), then rebuild the image.

## Troubleshooting: lessons from building this

| Symptom | Cause | Fix |
|---|---|---|
| Pod in `CrashLoopBackOff`, logs say `Failed to connect to Ollama` | The env var in the YAML was named `OLLAMA_HOST`, but the code reads `OLLAMA_URL`, so it fell back to `localhost`, which inside a pod is the pod itself | Name the env var exactly `OLLAMA_URL`, include `http://` |
| Client gets "connection forcibly closed by peer" | No ready pod behind the Service, or a stale tunnel port | `kubectl get pods` must show `1/1 Running`; use the port from the current `minikube service` output |
| `405` / `404` / `422` | Request doesn't match the API | Use `GET /ask?question=...` |
| `ErrImageNeverPull` | Image built on the host but not loaded into minikube | `minikube image load rag-app` |

Debugging order that worked: `kubectl get pods` → `kubectl logs --previous` → `kubectl describe pod` → test connectivity from a throwaway pod (`kubectl run testcurl --rm -it --image=curlimages/curl --restart=Never -- sh`) → read the code.

## Study guides

The [`docs/`](docs/) folder has two beginner-friendly, interactive guides written alongside this project. Download them and open them in a browser:

- **Docker Deployment Basics:** images, containers, ports, the localhost trap.
- **Kubernetes Deployment Basics:** pods, Deployments, Services, debugging, and a searchable `kubectl` / `minikube` command reference.

## Credits

Built while following the NextWork [Deploy a RAG API to Kubernetes](https://nextwork.ai/projects/c7d88b59-89df-52af-b9d7-13bf1777e1c8?track=high) project, adapted for a personal-profile RAG app.
