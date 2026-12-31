# Phase 9 — Deployment preparation

The Compose configuration runs the frontend behind Nginx, the FastAPI backend, and Ollama. Only the frontend port is published, on loopback. Chroma data, audit logs, and Ollama models use named volumes. The backend allows the Compose hostname `ollama` only when explicitly enabled by the Compose configuration.

## Run with Docker Compose

Install Docker with Compose. In PowerShell, from the repository root, set two distinct local tokens in the current terminal. Keep the values private.

```powershell
$env:RAGSHIELD_EMPLOYEE_TOKEN = Read-Host "Choose an employee token"
$env:RAGSHIELD_HR_TOKEN = Read-Host "Choose a different HR token"
docker compose up --build -d
docker compose exec ollama ollama pull nomic-embed-text
docker compose exec ollama ollama pull qwen3:8b
```

Index the documents from the same terminal through the backend inside the Compose network.

```powershell
$headers = @{ Authorization = "Bearer $env:RAGSHIELD_HR_TOKEN" }
docker compose exec -T backend python -c "import urllib.request,os; r=urllib.request.Request('http://127.0.0.1:8000/documents/index',method='POST',headers={'Authorization':'Bearer '+os.environ['RAGSHIELD_HR_TOKEN']}); print(urllib.request.urlopen(r,timeout=300).read().decode())"
Invoke-RestMethod http://127.0.0.1:5173/api/ready
```

Open http://127.0.0.1:5173. The readiness endpoint returns HTTP 503 until tokens, model names and a populated index are detected. It checks installed model names and collection count, and does not run inference.

Stop with `docker compose down`. Named volumes persist across stops. Model downloads can require substantial disk space and memory. CPU inference is the default.

## CI

GitHub Actions runs backend tests, dataset validation, frontend tests and the frontend build on pushes and pull requests. These checks use mocked model calls and do not download models.

## Scope

This configuration supports a local container demo. Public hosting requires individual authentication, TLS, rate limiting, operational monitoring and appropriate storage controls. The Compose service has no public Ollama port.
