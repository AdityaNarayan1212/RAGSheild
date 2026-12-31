# RAGShield

For the container setup and readiness checks, see [Phase 9 deployment preparation](docs/phase-9.md).

RAGShield is a learning project for building and testing a locally run, access-controlled Retrieval-Augmented Generation (RAG) application. The NovaTech assistant answers employee questions from fictional company documents while keeping HR-only material restricted. The project includes a local React interface, an adversarial test console, and backend security regression tests.

## Current status

Phase 1 provides the FastAPI foundation. Phase 2 adds local bearer-token roles and keyword search over fictional employee and HR Markdown files. Phase 3 writes local JSON Lines audit events for searches and denied authentication attempts. Phase 4 adds local Ollama embeddings and a persistent Chroma vector index with role-filtered semantic retrieval. Phase 5 generates answers from authorized local passages and returns server-selected source references. Phase 6 adds a React/Vite interface, live read-only API probes, isolated synthetic security fixtures, and regression tests. Phase 7 adds an optional retrieval relevance cutoff and a project-wide guide. Phase 8 adds an HR-authorized view of sanitized audit activity. A successful health check only confirms that the API responds; it does not prove application security.

See [ROADMAP.md](ROADMAP.md) for delivered features, [docs/project-summary.md](docs/project-summary.md) for the complete project guide, and the phase notes under `docs/` for setup and boundaries.

## Planned architecture

- Python and FastAPI provide the backend API.
- Ollama will run the language model locally (`qwen3:8b`) and the embedding model (`nomic-embed-text`).
- ChromaDB will store local document embeddings.
- React, Vite, JavaScript, and CSS provide the local frontend.
- pytest and Vitest verify backend behavior, frontend response handling, and selected security controls.
- Local bearer tokens select the demo employee or HR role for protected routes.
- The audit log records event type, role, outcome, and result count without credentials or document content.
- Ollama creates embeddings locally; Chroma persists vectors under `data/chroma`.

No paid API, hosted inference service, or cloud database is required.

## Prerequisites

Install these tools from their official sources:

- Python 3.10 or newer: <https://www.python.org/downloads/>
- Git: <https://git-scm.com/downloads>
- Node.js 22.12+ or 20.19+ (includes npm): <https://nodejs.org/en/download>
- Ollama: <https://ollama.com/download>

Python is needed for the backend, and Node.js/npm run the frontend. Install Ollama to use Phase 4 semantic indexing and Phase 5 local answer generation. Installing either dependency set does not download an Ollama model.

After installation, open a new PowerShell window and check the tools:

```powershell
python --version
python -m pip --version
git --version
node --version
npm --version
ollama --version
```

## Set up on Windows

Run these commands from the project folder in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The requirements are limited to this phase:

- `fastapi` builds the API and its route.
- `uvicorn` runs the development server.
- `pytest` runs automated tests.
- `httpx` provides the HTTP client used by the API and test client.
- `chromadb` stores local embeddings and document metadata.

If PowerShell blocks virtual environment activation, use Command Prompt without changing the machine's execution policy:

```bat
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
```

You can also avoid activation by calling `.venv\Scripts\python.exe` directly.

## Run the backend

With the virtual environment active, configure two different local demo tokens and start the server in the same PowerShell window:

```powershell
$employeeToken = Read-Host 'Choose a local employee token and remember it for sign-in'
$hrToken = Read-Host 'Choose a different local HR token and remember it for sign-in'
$env:RAGSHIELD_EMPLOYEE_TOKEN = $employeeToken
$env:RAGSHIELD_HR_TOKEN = $hrToken
python -m uvicorn app.main:app --reload --host 127.0.0.1 --no-access-log
```

Open <http://127.0.0.1:8000/health> to see `{"status":"ok"}`. Stop the server with **Ctrl+C** in its terminal.

Search local documents by passing one of those tokens in an Authorization header. The employee token can search only `data/source/employee`; the HR token can search both employee and HR files. The `data/source/security-tests` folder is never searched.

```powershell
$headers = @{ Authorization = "Bearer $env:RAGSHIELD_EMPLOYEE_TOKEN" }
Invoke-RestMethod -Uri 'http://127.0.0.1:8000/documents/search?q=leave' -Headers $headers
```

The tokens are local development credentials, not a production identity system. Keep any real values out of Git, and do not use the sample token values from tests outside testing.

Audit events are appended to `logs/audit.jsonl` by default. Set `RAGSHIELD_AUDIT_LOG` to choose another local path. The `logs/` directory is excluded from Git. The recommended Uvicorn command disables access logging because its default request line includes keyword-search query strings.

The frontend's **Audit trail** page requests up to 100 recent events from `GET /audit/events`. The backend requires the HR token and returns only timestamp, action, role, outcome, and result count; it never serves the raw log lines.

To enable semantic search, install Ollama from <https://ollama.com/download>, then download the configured embedding model yourself:

```powershell
ollama pull nomic-embed-text
```

The application never downloads models automatically. With Ollama running and the role tokens configured, the HR role can index the fictional source documents:

```powershell
$hrHeaders = @{ Authorization = "Bearer $env:RAGSHIELD_HR_TOKEN" }
Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8000/documents/index' -Headers $hrHeaders
```

Use either token to search the index. Employee results are filtered to employee metadata inside Chroma; HR can retrieve employee and HR results.

```powershell
$headers = @{ Authorization = "Bearer $env:RAGSHIELD_EMPLOYEE_TOKEN" }
Invoke-RestMethod -Uri 'http://127.0.0.1:8000/documents/semantic-search?q=leave' -Headers $headers
```

You can optionally set `RAGSHIELD_MAX_COSINE_DISTANCE` in the backend process environment to filter weak matches before they are returned or sent to the answer model. Chroma's configured cosine distance ranges from 0 to 2; lower values are stricter. Leave it unset until you calibrate it against representative questions with your configured embedding model. See [docs/phase-7.md](docs/phase-7.md).

Ask a question using the same role token. The answer uses only the role-filtered retrieved passages, and the source list is constructed by the API from those passages.

```powershell
$body = @{ query = 'How do employees request leave?' } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8000/documents/answer' -Headers $headers -ContentType 'application/json' -Body $body
```

Install the configured local generation model manually before using the answer endpoint:

```powershell
ollama pull qwen3:8b
```

The application never downloads models automatically. Prompt instructions reduce the chance that retrieved text is treated as commands, but they do not guarantee protection from prompt injection.

## Run the frontend

Keep the backend running in one PowerShell window. Open a second window from the repository folder:

```powershell
cd frontend
npm install
npm run dev
```

Open <http://127.0.0.1:5173>. The Vite server proxies `/api` requests to `http://127.0.0.1:8000`; both servers bind to loopback. Sign in with one of the tokens configured in the backend window. The token stays in page memory and is cleared when you sign out or refresh.

Run the frontend checks from `frontend/`:

```powershell
npm test
npm run build
```

The Security Lab sends actual read-only HTTP requests and records response status and assertions. Answer-generation probes need the local Ollama embedding and chat models; an HTTP 503 is shown as blocked. The test fixture under `data/source/security-tests/` is not included in normal indexing or search. Run `python scripts/validate_dataset.py` from the repository root to check that boundary.

## Run the tests

```powershell
python -m pytest
python scripts/validate_dataset.py
```

If the virtual environment activation script is unavailable, call its interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts\validate_dataset.py
```

The tests check the health response, token validation, keyword and vector-search role isolation, HR indexing permission, local embedding and chat requests, chunking, answer-source handling, ignored role overrides, security-fixture isolation, and that audit entries omit tokens and search text.

## Troubleshooting

- **`python` is not recognized:** install Python from the official link above, enable its PATH option in the installer if offered, then open a new terminal. Do not change system PATH automatically as part of this project.
- **`pip` is not found:** use `python -m pip` to run pip through the selected Python installation.
- **PowerShell refuses activation:** use the Command Prompt activation commands above, or call `.venv\Scripts\python.exe` directly. No machine-wide policy change is needed.
- **`No module named fastapi`:** activate `.venv` and run `pip install -r requirements.txt` from this folder.
- **Port 8000 is busy:** start Uvicorn with `--port 8001` and open `http://127.0.0.1:8001/health`.

## Git safety

The `.gitignore` excludes virtual environments, secrets, local ChromaDB data, logs, generated sensitive security-test data, and frontend build artifacts. It keeps `.env.example` and the synthetic fixture file available as documentation and test data.

Phase 8 is published on `phase-8-hr-audit-view`. Review local changes before publishing additional work:

```powershell
git status --short --branch
git log -5 --oneline --decorate
```

## How this connects to the future RAG pipeline

The backend filters local source documents by roles resolved from distinct bearer tokens, records minimal local audit events, retrieves authorized passages using local embeddings, and generates answers using a local model. The frontend displays returned text and citations without interpreting model HTML. Automated and live checks cover specific invariants but do not prove security against every attack.

