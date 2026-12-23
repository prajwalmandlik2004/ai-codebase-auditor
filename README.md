# AI Codebase Auditor

Connect a GitHub repository, get an AI-assisted audit of its code, and turn the findings into a pull request.

AI Codebase Auditor parses Python, JavaScript, and TypeScript files with tree-sitter, maps how they depend on each other in Neo4j, and uses GPT-4o to look for code smells, security vulnerabilities, dead code, and circular dependencies. You can review the results in a dashboard, pick the findings you want fixed, check the generated diff, and open a PR on GitHub.

## Features

- **Multi-pass code analysis:** separate GPT-4o passes for code smells, vulnerabilities, dead code, and circular dependencies, with severity, confidence, and suggested fixes.
- **Rule-based checks:** flags long functions, oversized classes, long parameter lists, possible hardcoded secrets, and `eval`/`exec` use. These work without an OpenAI key.
- **Interactive dependency graph:** a zoomable, draggable D3.js graph of file imports, backed by Neo4j.
- **Automated fix PRs:** generates fixes for selected findings, shows the diff, and opens a pull request only when you choose to push. If you don't have write access, it works through a fork.
- **Live progress:** audit status streams to the browser over Server-Sent Events.
- **Health scores and trends:** a 0–100 score per audit, per-file complexity and maintainability scores, and history over time.
- **GitHub sign-in:** OAuth login, with GitHub access tokens encrypted before they are stored.

## How it works

```mermaid
flowchart LR
    A[GitHub repo] --> B[Parse with tree-sitter]
    B --> C[Build graph in Neo4j]
    C --> D[Rule checks and GPT-4o passes]
    D --> E[Findings, scores, graph]
    E --> F[Generate fix and review diff]
    F --> G[Open pull request]
```

## Tech stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js 14, TypeScript, Tailwind CSS, shadcn/ui, D3.js, Recharts |
| Backend | FastAPI, SQLAlchemy (async), Alembic |
| AI | OpenAI GPT-4o |
| Code parsing | tree-sitter |
| Databases | PostgreSQL 16, Neo4j 5 |
| Auth | NextAuth.js v5 with GitHub OAuth, JWT |
| Local infrastructure | Docker Compose |

## Getting started

You need Python 3.12+, Node.js 18.17+, Docker, a GitHub OAuth app, and an OpenAI API key. [SETUP_GUIDE.md](SETUP_GUIDE.md) explains how to get the credentials.

**1. Start the databases** from the project root:

```bash
docker compose up -d
```

**2. Start the backend:**

```bash
cd backend
cp .env.example .env    # add your keys
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

**3. Start the frontend** in a new terminal:

```bash
cd frontend
cp .env.local.example .env.local    # add your keys
npm install
npm run dev
```

| Service | URL |
| --- | --- |
| App | http://localhost:3000 |
| API docs (Swagger) | http://localhost:8000/docs |
| Neo4j Browser | http://localhost:7474 |

The database passwords in `docker-compose.yml` are for local development only. Change them before deploying.

## Project structure

```
├── backend/
│   ├── alembic/          # Database migrations
│   └── app/
│       ├── ai/           # OpenAI client, prompts, response parsing
│       ├── parsers/      # tree-sitter parsers
│       ├── routers/      # API endpoints
│       └── services/     # Audit pipeline, graph, scoring, GitHub, refactoring
├── frontend/
│   └── src/
│       ├── app/          # Pages
│       ├── components/   # Dashboard, graph, charts, diff viewer
│       └── hooks/        # Data fetching and live progress
├── docker-compose.yml    # PostgreSQL and Neo4j
└── SETUP_GUIDE.md        # Credential setup
```

## Limitations

- Each audit covers up to 400 files of up to 200 KB by default. Both limits can be changed in `backend/.env`.
- Function calls are matched by name, so dead-code results are hints to check, not proof.
- Imports that use path aliases such as `@/components` are not resolved in the dependency graph.
- AI findings and fixes can be wrong. Review every diff before merging.
- Audited source code is sent to the OpenAI API when a key is configured.
