# 🚀 Start here

You need Python 3.12 or later, Node.js 22.12 or later, and a [Google AI key](https://aistudio.google.com/app/apikey) (free tier available). For another provider, or Ollama without any key, see [Choosing an LLM](README.md#-choosing-an-llm).

**1. Install the backend** (once)

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
```

Then put your key in `backend/.env`, on the `GOOGLE_API_KEY=` line.

**2. Start the backend** (first terminal)

```bash
cd backend
source venv/bin/activate
python check_config.py
uvicorn app.main:app --reload
```

**3. Start the frontend** (second terminal)

```bash
cd frontend
npm install
npm run dev
```

**4. Open http://localhost:5173**

- [ ] **Télécharger**: upload `demo-documents/contract-1.docx`
- [ ] **Documents**: click **Indexer** and wait for « Indexé »
- [ ] **Chat**: ask « Quelles sont les pénalités de retard ? »
- [ ] **Analyser**: run the contract analysis

## 📚 Going further

| File | Content |
|------|---------|
| [README.md](README.md) | Settings, deployment, API |
| [docs/QUICKFIX.md](docs/QUICKFIX.md) | Troubleshooting |
| [docs/PROJECT_OVERVIEW.md](docs/PROJECT_OVERVIEW.md) | Architecture |
| [demo-documents/README.md](demo-documents/README.md) | Sample contracts, and questions to ask |
