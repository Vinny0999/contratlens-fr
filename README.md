# ContratLens FR 🇫🇷

A French contract analysis assistant. Upload a contract (PDF or Word), ask questions about it in French, and get answers that cite the articles they come from.

**Live site:** https://contratlens-fr.vercel.app. It only hosts the interface: to use the app fully, run it on your computer (see [Quick start](#-quick-start)) or [host the backend](#-deployment).

## 🎯 Features

- **Questions and answers** on one contract, or on all of them at once, with the source of every answer: document, article, page and excerpt
- **Structured analysis**: summary, contract type, scope, needs, deliverables, deadlines, risks and penalties, mandatory documents, missing information
- **PDF and DOCX**, including tables. Scanned PDFs need text recognition (OCR) first, and password-protected ones have to be unlocked
- **Your choice of LLM**: Google Gemini, OpenAI, Anthropic Claude, or Ollama to keep everything on your computer
- **Works in part without an LLM**: upload and indexing run locally, without any API key

## 🏗️ How it works

| Layer | Technology |
|-------|------------|
| Frontend | React, Vite |
| Backend | FastAPI (Python) |
| LLM | Google Gemini, OpenAI, Anthropic or Ollama |
| Embeddings | `multilingual-e5-small`, run locally with sentence-transformers |
| Vector database | ChromaDB |
| Documents and analyses | SQLite |
| Text extraction | PyMuPDF, python-docx |

1. The document is uploaded, and its text extracted.
2. The text is split into passages that follow the articles of the contract.
3. Each passage is turned into a vector and stored in ChromaDB.
4. For each question, the closest passages are retrieved.
5. The LLM answers from these passages only, and the app shows them as sources.

More details in [docs/PROJECT_OVERVIEW.md](docs/PROJECT_OVERVIEW.md).

## 🚀 Quick start

You need **Python 3.12 or later**, **Node.js 22.12 or later**, and an API key for one of the LLM providers (or [Ollama](https://ollama.com/download)).

### 1. Get the code

```bash
git clone https://github.com/Vinny0999/contratlens-fr.git
cd contratlens-fr
```

### 2. Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
```

Open `backend/.env` and fill in the key of your provider ([which one?](#-choosing-an-llm)). Then check the settings and start the server:

```bash
python check_config.py
uvicorn app.main:app --reload
```

The API runs on http://localhost:8000, and its documentation on http://localhost:8000/docs.

### 3. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

### 4. Try it

1. On **Télécharger**, upload `demo-documents/contract-1.docx`.
2. On **Documents**, click **Indexer**. The first time, the embedding model is downloaded (about 470 MB).
3. Click **Chat** and ask « Quelles sont les pénalités de retard ? », or click **Analyser**.

If something does not work, see [docs/QUICKFIX.md](docs/QUICKFIX.md).

## 🤖 Choosing an LLM

Set `LLM_PROVIDER` in `backend/.env`, with the matching key:

| `LLM_PROVIDER` | Key | Default model | Get a key |
|----------------|-----|---------------|-----------|
| `google` (default) | `GOOGLE_API_KEY` | `gemini-3.8-flash` | [Google AI Studio](https://aistudio.google.com/app/apikey), has a free tier |
| `openai` | `OPENAI_API_KEY` | `gpt-5.6-terra` | [OpenAI](https://platform.openai.com/api-keys) |
| `anthropic` | `ANTHROPIC_API_KEY` | `claude-haiku-5-5` | [Claude Console](https://platform.claude.com) |
| `ollama` | none | `qwen2.5:7b` | Run `ollama pull qwen2.5:7b` |

Providers retire old models regularly. To use another one, set `GOOGLE_MODEL`, `OPENAI_MODEL`, `ANTHROPIC_MODEL` or `OLLAMA_MODEL`: no code change is needed.

### Confidentiality

Documents and the search index stay on the machine that runs the backend. With Google, OpenAI or Anthropic, **the text of the contract is sent to that provider** for each question (the relevant passages) and each analysis (the whole contract). Read their terms before using confidential contracts, free tiers in particular: Google can use the content sent through its free tier to improve its products. With Ollama, nothing leaves your computer.

## 🔧 Configuration

Nothing needs to be changed in the code: every address, key and model name is a setting.

**Backend**: `backend/.env`, or environment variables on a server. All the settings and their default values are in [backend/.env.example](backend/.env.example). The main ones:

| Setting | Default | Purpose |
|---------|---------|---------|
| `LLM_PROVIDER` | `google` | See above |
| `CORS_ORIGINS` | `http://localhost:5173,http://localhost:3000` | Frontends allowed to call the API, separated by commas |
| `UPLOAD_DIR`, `DATABASE_PATH`, `CHROMA_PERSIST_DIRECTORY` | in `data/` | Where the data is stored |
| `MAX_UPLOAD_SIZE_MB` | `50` | Maximum size of a document |
| `EMBEDDING_MODEL` | `intfloat/multilingual-e5-small` | If you change it, index the documents again and adjust `MIN_RELEVANCE_SCORE` |

**Frontend**: `frontend/.env.development` for `npm run dev`, `frontend/.env.production` for `npm run build`. To change a value on your computer only, put it in `frontend/.env.development.local`.

| Setting | Purpose |
|---------|---------|
| `VITE_API_URL` | Full address of the backend, with `https://` or `http://` and without `/api/v1`. When empty, the site runs in demo mode |
| `VITE_GITHUB_URL` | Link of the « Voir sur GitHub » button. When empty, the button is hidden |

The `VITE_` values are visible to anyone who opens the site. API keys only go in the backend settings.

## 🌐 Deployment

**Frontend.** It is deployed on Vercel, with `frontend` as the root directory. Without a backend, the site shows « Mode démo ». Once a backend is hosted:

1. Set `VITE_API_URL` to its address on Vercel, `https://` included, then redeploy: the value is fixed when the site is built.
2. Set `CORS_ORIGINS` to the address of the site on the backend, for example `https://contratlens-fr.vercel.app`.

The site is a single-page app: the host has to serve `index.html` for every address, or refreshing a page such as `/documents` gives a 404 error. On Vercel, [frontend/vercel.json](frontend/vercel.json) takes care of it.

**Backend.** It needs a host that runs Python continuously, with a persistent disk for `data/` and about 2 GB of memory for the embedding model, so Vercel does not suit it. Start it with:

```bash
HOST=0.0.0.0 PORT=8000 python -m app.main
```

It must be served over HTTPS, or browsers will block the calls from the site.

> ⚠️ There are no user accounts yet. Anyone who can reach the backend can read every uploaded contract and use your API key. Do not put confidential documents on a public backend.

## 📚 API

All the paths start with `/api/v1`.

| Method and path | Purpose |
|-----------------|---------|
| `GET /status` | LLM in use, whether it is configured, upload limits |
| `POST /documents/upload` | Upload a document |
| `GET /documents`, `GET /documents/{id}` | List the documents, get one |
| `POST /documents/{id}/index` | Index a document, in the background |
| `POST /chat/{id}` | Ask a question about a document |
| `POST /chat/kb` | Ask a question about all the indexed documents |
| `POST /chat/feedback` | Rate an answer (only logged for now) |
| `POST /analysis/{id}` | Analyze a document |
| `GET /analysis/{id}` | Get its last analysis |

`GET /health`, without the prefix, tells whether the server is running.

## 🧪 Tests

```bash
# Backend: no API key nor model download needed
cd backend
python -m pytest

# Frontend
cd frontend
npm run lint
npm run build
```

`backend/test-backend.sh` checks a running backend. For another address than `http://localhost:8000`, set `BACKEND_URL`.

## 📁 Project structure

```
contratlens-fr/
├── backend/
│   ├── app/
│   │   ├── api/          # Endpoints
│   │   ├── core/         # Settings, logs, errors
│   │   ├── models/       # Data models
│   │   └── services/     # Parsing, search, LLM, analysis, storage
│   ├── tests/
│   ├── .env.example      # Every setting, with its default value
│   └── check_config.py   # Checks the installation and the settings
├── frontend/
│   └── src/
│       ├── components/
│       ├── pages/
│       └── utils/        # Settings, API client
├── data/                 # Uploads, database, search index (not in git)
├── demo-documents/       # Sample contracts
└── docs/
```

## 🚧 Roadmap

- [ ] User accounts
- [ ] Deleting documents
- [ ] Multi-document comparison
- [ ] Export of the analysis to PDF
- [ ] Reranking with cross-encoders

## 🤝 Contributing

Issues and pull requests are welcome on [GitHub](https://github.com/Vinny0999/contratlens-fr).

## 📄 License

MIT
