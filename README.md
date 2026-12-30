# Shiphny

[![CI](https://github.com/ahmedgeeter/shiphny-ai-support/actions/workflows/ci-cd.yaml/badge.svg)](https://github.com/ahmedgeeter/shiphny-ai-support/actions/workflows/ci-cd.yaml)

AI customer support in Arabic and English for a **fictional** shipping company. This is an independent demo project: the company, its prices, customers and shipments are all sample data, and it was not built for a real business.

**[Open the demo](https://shiphny-ai-support.vercel.app/)**. The backend runs on free hosting, so the first reply can take up to a minute.

## Problem

A support agent that can read and cancel shipments must not be talked into showing one customer's data to another. A rule in the prompt is not enough, because the customer also writes into the prompt. Here the model can ask for an action, but Python code decides whether it is allowed.

## Architecture

```mermaid
flowchart LR
    U[Customer] --> W[React frontend]
    W -->|REST| A[FastAPI backend]
    A --> G[LangGraph agent]
    G <-->|tool calls| T[Tools with identity checks]
    T --> D[(PostgreSQL or SQLite)]
    G --> M{Model provider}
    M -->|1| Q[Groq]
    M -->|2| E[Gemini]
    M -->|3| O[OpenAI]
    M -->|all failed| F[Rule-based reply]
```

- **Tools by role.** Reading or cancelling a shipment needs the owner's email or full phone number. Billing needs both. Only admins get the customer search tool.
- **Provider fallback.** The backend uses whichever keys are set, in the order above. If every provider fails, the reply is a fixed one marked `"source": "fallback"`.
- **Memory.** Each user and session has a separate conversation, kept in the backend process.

## Tech stack

| Part | Tools |
|---|---|
| Backend | Python 3.12, FastAPI, LangGraph, SQLAlchemy (async), Alembic |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS |
| Data | PostgreSQL in Docker Compose, SQLite by default |
| Delivery | Docker, GitHub Actions, Vercel (frontend), Render (backend) |

The `k8s/` and `infrastructure/` folders hold a Helm chart, an Argo CD application and Terraform for AWS EKS. They are templates and have not been used for a live cluster.

## Run it

```bash
git clone https://github.com/ahmedgeeter/shiphny-ai-support.git
cd shiphny-ai-support
cp backend/.env.example backend/.env   # add at least one model key
docker compose up --build
```

- Frontend: `http://localhost:3000`
- API docs: `http://localhost:8000/api/docs`

Without a model key the chat still works, but gives only the rule-based replies.

## Tests

```bash
cd backend
pip install -r requirements.txt -r requirements-dev.txt
pytest
```

The tests use a temporary SQLite database and a local fake model server, so they need no API keys.

Knowledge search has its own check on 35 hand-written questions, each labelled with the article that answers it. Run `python scripts/eval_retrieval.py` in `backend`:

| Questions | Right article first | Right article in the top 3 |
|---|---|---|
| Arabic (20) | 19 | 19 |
| English (15) | 14 | 15 |

This is a small set written for this project, so it catches regressions but does not predict results on real customer questions.

## Limitations

- Answer quality has not been measured. The tests cover permissions, tools, fallback and knowledge search, not how good the replies are.
- Conversation memory is lost on restart and is not shared between replicas.
- An email or phone number is a weak proof of identity. A real company would send a one-time code.
- Knowledge search matches keywords, not meaning.

## Next

1. Build a labelled set of Arabic and English support questions and measure answer accuracy and tool choice.
2. Compare keyword search with embeddings and hybrid search on Egyptian Arabic questions.
3. Store conversations in the database.
