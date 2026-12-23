# Campus Guide — Student Services Assistant

A hackathon MVP that answers policy questions with cited passages, handles synthetic attendance and leave checks with deterministic rules, accepts policy uploads, and reports retrieval quality.

## Run the full demo with Docker Compose

Requirements: Docker Desktop with Compose, plus enough memory and disk for Ollama and the sentence-transformer model. Vite's frontend is built with Node 22 inside Docker.

```powershell
Copy-Item .env.example .env
docker compose up --build -d
docker compose exec ollama ollama pull llama3.2:1b
```

The first build downloads Python packages; the first policy query downloads the sentence-transformer model. Ollama needs its separate model pull shown above. The API starts with extractive cited answers before the Ollama model is ready.

- Frontend: <http://localhost:5173>
- Swagger API docs: <http://localhost:8000/docs>
- Ollama API: <http://localhost:11434>

Check the model download with:

```powershell
docker compose exec ollama ollama list
```

Useful commands:

```powershell
docker compose logs -f api
docker compose down
```

`docker compose down` stops the services and keeps the named volumes containing the student records, Chroma index, embedding cache, and Ollama model.

## Core demo APIs

- `POST /api/chat` — policy RAG or deterministic student-service response.
- `POST /api/students` — add a synthetic student profile to SQLite.
- `POST /api/synthetic-data` — add one synthetic policy document to Chroma.
- `POST /api/ingest` — upload a `.txt`, `.md`, or text-based `.pdf` policy.
- `POST /api/evaluation/run` — evaluate 20 retrieval questions.

All bundled policies and student profiles are synthetic demo data.
