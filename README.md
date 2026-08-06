# Clarion

**From complexity to clarity.**

Clarion is a RAG (Retrieval-Augmented Generation) tool that turns any public GitHub repository into a queryable knowledge base. Clone a repo, ask plain-English questions about it, and get answers cited to the exact file and line — not a guess, a reference you can check yourself.

Try it: clone a small repo, ask "how does the `X` class work?", and get back an answer with clickable footnote citations pointing straight at the real source.

---

## Why this exists

Understanding an unfamiliar codebase usually means grepping around, reading files out of order, and guessing how pieces connect. Clarion parses a repository with `tree-sitter` (a real AST, not regex), retrieves the most relevant functions/classes for your question using hybrid search, and answers strictly from that retrieved code — with every claim traceable back to a specific file and line range.

---

## How it works

```
GitHub URL
    │
    ▼
 Clone  →  Parse (tree-sitter AST)  →  Extract (functions/classes/methods)
    │
    ▼
 Chunk  →  Embed (384-dim vectors)  →  Store (Postgres + pgvector)
    │
   ... repository is now indexed ...
    │
    ▼
 Question → Embed → Hybrid Retrieval (vector + BM25, fused via RRF)
    │
    ▼
 Rerank (cross-encoder) → Prompt (+ conversation history) → Gemini → Cited answer
```

---

## Features

- **Real AST parsing** — tree-sitter builds an actual syntax tree per language, so extraction is structural, not pattern-matched
- **Hybrid retrieval** — dense vector search (pgvector) + keyword search (BM25), fused with Reciprocal Rank Fusion, so exact identifiers and paraphrased questions both find the right code
- **Cross-encoder reranking** — narrows retrieved candidates down to the most precise matches before they reach the model
- **Cited answers** — every claim traces to a specific file and line range, shown as inline footnote markers, expandable in place
- **Persistent conversation history** — sessions are saved per repository; come back days later and continue where you left off, with the model remembering prior turns
- **Multi-repository support** — clone and index multiple repos under one account, each with its own history
- **Guest / free-trial mode** — ask up to 5 questions against a public demo repo with no account required
- **JWT authentication** — register/login, bcrypt password hashing

---

## Tech stack

**Backend**
- Flask · Postgres (via [Neon](https://neon.tech)) + `pgvector` · `tree-sitter` · `sentence-transformers` (`bge-small-en-v1.5` embeddings, `bge-reranker-base` reranking) · `rank_bm25` · Google Gemini (`gemini-2.5-flash-lite`) · `flask-jwt-extended` · `bcrypt`

**Frontend**
- React (Vite) · React Router · `lucide-react` · plain CSS with custom properties (no framework) — [IBM Plex Sans / IBM Plex Mono](https://fonts.google.com/specimen/IBM+Plex+Sans) typography

**Why Postgres + pgvector instead of FAISS?** FAISS's on-disk index would get wiped on every redeploy on free hosting platforms (ephemeral disk). Moving vector storage into Postgres means it persists independently of the app container — no separate vector database service to run or pay for.

---

## Project structure

```
Clarion/
├── backend/
│   ├── app.py                    # Flask entry point
│   ├── config.py                 # env var loading/validation
│   ├── db.py                     # Postgres connection + schema init
│   ├── routes/                   # auth, repository, chat, guest blueprints
│   ├── models/                   # user, chat_session, and pipeline dataclasses
│   ├── parsers/ treesitter/      # tree-sitter parsing + language config
│   ├── extractors/                # AST → Symbol extraction
│   ├── builders/                  # Symbol → CodeChunk → prompt assembly
│   └── services/                  # embedding, retrieval, hybrid search, LLM orchestration
│
└── frontend/
    ├── src/
    │   ├── pages/                # GuestLanding, Login, Register, MainApp
    │   ├── components/           # shared/, landing/, auth/, workspace/
    │   ├── context/               # Auth + Theme (dark/light)
    │   ├── api/                   # one file per backend blueprint
    │   └── styles/                # design tokens (colors, type, spacing)
    └── vite.config.js
```

---

## Getting started

### Prerequisites
- Python 3.11+
- Node.js 18+
- A [Neon](https://neon.tech) Postgres database (free tier works) with the `pgvector` extension available
- A [Gemini API key](https://ai.google.dev/)

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
cp .env.example .env         # then fill in your real values
python app.py
```

`.env` requires:
```
GEMINI_API_KEY=
DATABASE_URL=postgresql://user:password@host/dbname?sslmode=require
JWT_SECRET_KEY=
JWT_ACCESS_TOKEN_EXPIRES_DAYS=7
GUEST_QUESTION_LIMIT=5
CLONE_BASE_DIR=storage/clones
```

Tables and the `vector` extension are created automatically on first run — no manual migration step.

### Frontend

```bash
cd frontend
npm install
cp .env.example .env         # VITE_API_BASE_URL=http://localhost:5000
npm run dev
```

Visit `http://localhost:5173`.

---

## API overview

| Method | Route | Auth | Description |
|---|---|---|---|
| POST | `/routes/auth/register` | — | Create an account |
| POST | `/routes/auth/login` | — | Log in |
| POST | `/routes/repository/clone` | JWT | Clone a GitHub repo |
| POST | `/routes/repository/index` | JWT | Parse, embed, and store a cloned repo |
| GET | `/routes/repository/list` | JWT | List your repositories |
| POST | `/routes/chat` | JWT | Ask a question (creates/continues a session) |
| GET | `/routes/chat/sessions` | JWT | List your past sessions |
| GET | `/routes/chat/sessions/<id>` | JWT | Read one session's full history |
| GET | `/routes/guest/demo-repo` | — | Get the public demo repo + remaining free attempts |
| POST | `/routes/guest/chat` | — | Ask the demo repo a question (rate-limited) |

---

## Notes on scope

This is a portfolio project, and a few things are deliberately simplified:
- Indexing runs synchronously — a large repo will hold the request open for the duration
- Guest rate-limiting is cookie-based, not IP-based
- Conversation history is capped to the last few turns, with no summarization for long sessions yet

---

## Author

Built by **Prabanjan R** — [GitHub](https://github.com/prabanjan-ux)