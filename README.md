# 🚢 Shiphny — AI Support Agent for a Shipping Company

A customer support chat for a **fictional** Egyptian shipping company, built with **FastAPI**, **LangGraph** and **React**. The company, its prices and its shipments are demo data.

---

## 🏗️ Architecture Overview

One FastAPI backend serves the REST API and runs the agent:

```
┌──────────────────┐
│   React Client   │ (Vite / TypeScript / Tailwind)
└─────────┬────────┘
          │ REST             
          ▼
┌──────────────────┐
│  FastAPI Gateway │ (Auth, RBAC)
└────┬─────────┬───┘
     │         │
     │         ▼
     │    ┌──────────────────────────────────────────────┐
     │    │ LangGraph Agentic Workflow                   │
     │    │ - Cyclic State Machine                       │
     │    │ - Tools chosen by user role                  │
     │    │ - Multi-Provider Fallback                    │
     │    └──────────────────────────────────────────────┘
     ▼
┌──────────────┐
│  PostgreSQL  │
└──────────────┘
```

---

## ⚡ Core Engineering Highlights

- **Tool boundaries by role:** The agent answers shipment questions through tools. Reading or cancelling a shipment needs the owner's email or full phone number, billing needs both, and only admins get the customer search tool. These checks run in Python, not in the prompt.
- **Provider fallback:** Groq, then Gemini, then OpenAI, using whichever keys are set. If all fail, the API returns a canned reply marked `"source": "fallback"`.
- **Data layer:** Async SQLAlchemy models with Alembic migrations, on PostgreSQL in Docker Compose and SQLite by default.
- **Conversation memory:** Kept in the backend process, separately for each user and session. It is lost on restart and is not shared between replicas.
- **Containerized Infrastructure:** Declarative orchestration via Docker Compose for local development, with Helm charts and Terraform templates for Kubernetes (EKS). The live demo runs on Vercel and Render, not on EKS.

---

## 🚀 Getting Started

### 1. Clone & Configure

```bash
git clone https://github.com/ahmedgeeter/shiphny-ai-support.git
cd shiphny-ai-support
cp backend/.env.example backend/.env
```

### 2. Run with Docker Compose

```bash
docker-compose up --build
```

The services will spin up on:
- **Backend API:** `http://localhost:8000/api/docs`
- **Frontend App:** `http://localhost:3000`
- **PostgreSQL:** `localhost:5432`

### 3. Run the tests

```bash
cd backend
pip install -r requirements.txt -r requirements-dev.txt
pytest
```

The tests use a temporary SQLite database and a local fake model server, so they need no API keys.
