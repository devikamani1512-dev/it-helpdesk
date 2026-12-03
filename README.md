# Autonomous IT Helpdesk & Incident Resolution Agent

An agentic AI helpdesk that classifies IT issues, searches a knowledge base with Advanced and Agentic RAG, performs permitted actions through MCP tools, asks a human before risky actions, escalates unresolved incidents with a ticket, and auto-generates incident reports.

## Features

- **Issue classification**: category (Network, Software, Account, Hardware, Security, Other) and severity (Low, Medium, High, Critical).
- **Advanced RAG**: query rewriting, metadata filter by category, LLM reranking, de-duplication of chunks.
- **Agentic RAG**: the agent decides whether to search, rewrites the query and retries (max 3 attempts) when retrieval is weak, then escalates.
- **MCP tools**: `check_server_status`, `create_ticket`, `reset_password` (risky).
- **Human approval gate**: risky actions pause the graph until a human approves or rejects.
- **Escalation**: Critical issues and unanswerable issues create a ticket.
- **State**: incidents in PostgreSQL, chat history in Redis (1 hour TTL).
- **Incident reports**: auto-generated Markdown report per incident.
- **React frontend**: Chat tab (Approve/Reject buttons) and Incidents tab (reports).

## Architecture

```
START -> classify -> decide --chat--> chat -> END
                        |
                        kb
                        v
              rewrite -> retrieve -> route --good--> answer -> plan
                 ^                     |                         |
                 |---- weak, retry < 3 |                  none -> END
                                       |                  safe -> execute -> END
                       Critical / no retries left         risky -> approval -> execute -> END
                                       v
                                   escalate (create_ticket) -> END
```

## Tech Stack

| Area | Tools |
|---|---|
| Language / API | Python, FastAPI |
| LLM | Groq `openai/gpt-oss-120b` (main), Gemini `gemini-3.8-flash` (fallback) |
| Orchestration | LangChain, LangGraph |
| RAG | ChromaDB, HuggingFace `all-MiniLM-L6-v2` embeddings |
| Tools | MCP (stdio server and client) |
| Data | PostgreSQL 16, Redis 7 |
| Frontend | React (Vite), nginx |
| Deployment | Docker, Docker Compose |


## Setup

**Requirements:** Docker Desktop, Git, a Groq API key and a Google (Gemini) API key.

1. Clone the repo:

```bash
git clone https://github.com/devikamani1512-dev/it-helpdesk.git
cd it-helpdesk
```

2. Create your `.env` from the template and fill in real values (never commit `.env`):

```bash
cp .env.example .env
```

Windows PowerShell: `copy .env.example .env`

- `POSTGRES_PASSWORD` must match the password inside `DATABASE_URL`.
- `REDIS_PASSWORD` must match the password inside `REDIS_URL`.
- Use letters and numbers only in passwords (special characters break the URLs).
- `API_KEY` is any long random string.

3. Start everything:

```bash
docker compose up -d --build
```

4. Load the knowledge base (first run only), then restart the API:

```bash
docker compose exec api python -m app.rag.ingest
docker compose restart api
```

5. Wait about 20 seconds (the embedding model loads), then open:

- Frontend: http://localhost:3000
- API docs (Swagger): http://localhost:8000/docs

To stop: `docker compose down`. Do **not** use `-v`, it deletes the database data.

## API

All endpoints need the header `X-API-Key`.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/chat` | Send an issue. Returns the final result, or `approval_required` with a `run_id` |
| POST | `/upload` | Upload .txt / .log / .pdf (max 2 MB). Returns `file_id` to attach in `/chat` |
| POST | `/approve` | Body: `run_id`, `session_id`, `approve` (true/false). Resumes a paused run |
| GET | `/incidents` | List saved incidents |
| GET | `/report/{id}` | Incident report as Markdown |
| GET | `/history/{session_id}` | Recent chat messages from Redis |

Example:

```json
POST /chat
{"message": "my wifi has no internet", "session_id": "test1"}
```


## Security

- **Secrets**: API keys and passwords live only in `.env`, which is gitignored. The repo has only `.env.example` with placeholders.
- **Docker build safety**: `.dockerignore` keeps `.env`, `venv`, `.git` and `node_modules` out of the images.
- **API authentication**: every endpoint needs an `X-API-Key` header, checked with `secrets.compare_digest` (constant-time comparison).
- **CORS**: only the known frontend origins are allowed, and only GET and POST.
- **Input validation**: Pydantic limits message length (1000 chars) and checks `session_id` and `run_id` format.
- **Prompt and data safety**: passwords in user messages are redacted before they are stored or sent to the LLM. Report prompts use only the given facts, so the LLM cannot invent actions.
- **Human approval**: risky tools (`reset_password`) never run without an explicit approve from a human. Rejection is recorded as `action_rejected`.
- **Path traversal safe**: report file names are built from the integer incident ID only.
- **Network exposure**: PostgreSQL, Redis, API and frontend ports are bound to `127.0.0.1`. Database and Redis need passwords.
- **Containers**: the API runs as a non-root user (`appuser`) and the frontend uses `nginx-unprivileged`.
- **Key rotation**: rotate `API_KEY` and passwords by editing `.env`, then run `docker compose up -d --force-recreate api` and `docker compose up -d --build` (the key is baked into the React build).
- **Known limitation**: the API key in the React build is visible in the browser. This is fine for a demo. Production should use user login with JWT and role-based access.
- **File upload safety:** only `.txt`, `.log`, `.pdf` allowed; max 2 MB; filename is never used to save files (text is extracted in memory, so no path traversal); passwords are redacted from extracted text; text is truncated to 3000 characters; `/upload` needs the `X-API-Key` header.
## RAG Evaluation

Run with `python -m app.eval` (local venv). 28 questions: 20 easy and 8 hard (vague wording, Tanglish, typos). Each question has one

## Screenshots

### Chat (RAG answer with tool result)
![Chat](docs/screenshots/chat-wifi.png)

### Human approval for risky action
![Approval gate](docs/screenshots/approval-gate.png)

### Critical issue escalated with ticket
![Escalation](docs/screenshots/escalation-ticket.png)

### Incident report
![Incident report](docs/screenshots/incident-report.png)

- **File upload safety:** only `.txt`, `.log`, `.pdf` allowed; max 2 MB; filename is never used to save files (text is extracted in memory, so no path traversal); passwords are redacted from extracted text; text is truncated to 3000 characters; `/upload` needs the `X-API-Key` header.