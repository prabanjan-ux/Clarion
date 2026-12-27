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
 Chunk  →  Embed (384-dim vectors)  →  Store (local disk)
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
- **Hybrid retrieval** — dense vector search (NumPy cosine similarity over locally stored embeddings) + keyword search (BM25), fused with Reciprocal Rank Fusion, so exact identifiers and paraphrased questions both find the right code
- **Cross-encoder reranking** — narrows retrieved candidates down to the most precise matches before they reach the model
- **Cited answers** — every claim traces to a specific file and line range; compact source lists start collapsed and each citation can be expanded
- **Clarion companion** — the brace-shaped mascot reflects searching, cited answers, and request errors, with reduced-motion support
- **Persistent conversation history** — sessions are saved per repository with question-based titles and recent timestamps; come back later and continue where you left off
- **Multi-repository support** — clone, index, and delete repositories under one account, along with their indexes and chat history
- **Package migration reports** — compare Python package APIs across PyPI releases, scan cloned source for known usages, and review evidence-linked migration suggestions without changing files
- **Guest / free-trial mode** — ask up to 5 questions against a public demo repo with no account required
- **JWT authentication** — register/login, bcrypt password hashing

---

## Tech stack

**Backend**
- Flask · Local MySQL (`PyMySQL` for auth) · Local file storage + NumPy cosine similarity (repos, chunks, sessions) · `tree-sitter` · `sentence-transformers` (`bge-small-en-v1.5` embeddings, `bge-reranker-base` reranking) · `rank_bm25` · Google Gemini (`gemini-2.5-flash-lite`) · `flask-jwt-extended` · `bcrypt`

**Frontend**
- React (Vite) · React Router · `lucide-react` · plain CSS with custom properties (no framework) — [IBM Plex Sans / IBM Plex Mono](https://fonts.google.com/specimen/IBM+Plex+Sans) typography

**Why local MySQL + local storage?** User accounts (register/login) live in local MySQL, while cloned repositories, AST chunks, NumPy embeddings, and chat sessions are stored locally under `storage/` with zero external vector database services required.

---

## Project structure

```
Clarion/
├── backend/
│   ├── app.py                    # Flask entry point
│   ├── config.py                 # env var loading/validation
│   ├── db.py                     # MySQL connection + users table init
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
- A local MySQL server with a database created (e.g. `clarion`) for user authentication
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
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DATABASE=clarion
JWT_SECRET_KEY=
JWT_ACCESS_TOKEN_EXPIRES_DAYS=7
GUEST_QUESTION_LIMIT=5
CLONE_BASE_DIR=storage/clones
```

Tables are created automatically on first run — no manual migration step.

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
| DELETE | `/routes/repository/<id>` | JWT | Delete a repository, its index, and its chats |
| POST | `/routes/chat` | JWT | Ask a question (creates/continues a session) |
| GET | `/routes/chat/sessions` | JWT | List your past sessions |
| GET | `/routes/chat/sessions/<id>` | JWT | Read one session's full history |
| POST | `/routes/migration/reports` | JWT | Queue a package migration report (returns `202` and a `report_id`) |
| GET | `/routes/migration/reports/<report_id>` | JWT, owner | Poll a report's stage and result |
| GET | `/routes/guest/demo-repo` | — | Get the public demo repo + remaining free attempts |
| POST | `/routes/guest/chat` | — | Ask the demo repo a question (rate-limited) |

## Package migration reports

Pick a cloned repository, a PyPI package, the version you use and the version you want. Clarion lists every usage of the package in your Python files and says which ones the upgrade affects. It never imports or runs the package or your code, and never edits your files.

```bash
curl -X POST http://localhost:5000/routes/migration/reports \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"repository_id": 12, "package": "pandas", "current_version": "1.5.3", "target_version": "2.2.0"}'
```

**How it works**

1. Both wheels are downloaded from PyPI and indexed with `ast` (and `.pyi` stubs).
2. Every `.py` file in the clone is walked in scope order to find usages and infer receiver types. Files `ast` cannot parse fall back to tree-sitter and are marked `unverified`.
3. Release notes are read from GitHub Releases and the repository's changelog / what's-new files.
4. Code decides each status: `supported`, `deprecated`, `removed`, `renamed_or_relocated`, `signature_changed`, `behavior_changed` or `unverified`.
5. Gemini only explains findings and drafts code. A draft is shown only if it parses in place and the APIs it uses exist in the target version.

`supported` needs positive evidence, including readable notes for every release in the range. Otherwise a usage is `unverified`.

**Settings** (`backend/.env`): set `GITHUB_TOKEN`. Without it GitHub allows 60 requests an hour, notes go unread and many usages stay `unverified`. See `.env.example` for `GEMINI_MIGRATION_MODEL`, `GEMINI_MAX_CALLS` and `MIGRATION_MAX_JOBS_PER_USER`.

**Upgrading from an earlier version:** clones now live in `CLONE_BASE_DIR/<user_id>/<repository_id>`. Clone each repository again before indexing it or running a report. Existing chat indexes keep working.

**Tests**

```bash
cd backend
pip install -r requirements-dev.txt
pytest                                      # no network or API key needed
RUN_NETWORK_TESTS=1 pytest -m network -s    # real pandas, prints time and peak memory
python tests/smoke_packages.py              # Flask, Pydantic, NumPy; lists what was missed
```

**Known limits**

- Python only, one direct dependency at a time. Changes are suggested, never applied.
- Dynamic attributes, compiled code without stubs, and members inherited from another library cannot be verified.
- A method call on a value of unknown type is reported only when that use could break, and always as `unverified`.
- Behaviour changes are found by matching release-note passages that name the API, so some are missed and some are over-reported.
- Every release between the two versions counts, including later patches on an older branch.
- Jobs run inside the Flask process (one process assumed). A restart fails running jobs.

---

## Notes on scope

This is a portfolio project, and a few things are deliberately simplified:
- Indexing runs synchronously — a large repo will hold the request open for the duration
- Guest rate-limiting is cookie-based, not IP-based
- Conversation history is capped to the last few turns, with no summarization for long sessions yet

---

## Author

Built by **Prabanjan R** — [GitHub](https://github.com/prabanjan-ux)