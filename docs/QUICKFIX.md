# 🔧 Troubleshooting

Start with this, in `backend/` with the virtual environment activated. It checks the packages, the settings and the LLM:

```bash
python check_config.py
```

The bottom of every page of the site also shows the state of the backend.

## Messages of the app

| Message | What to do |
|---------|------------|
| **Backend hors ligne** | Start the backend (`uvicorn app.main:app --reload`). If it is running, check that `VITE_API_URL` has its address, and that `CORS_ORIGINS` in `backend/.env` has the address of the site |
| **Configuration requise**, « La clé … n'est pas configurée » | Fill in the key in `backend/.env`, then restart the backend |
| « L'appel au LLM … a échoué » | The reason is in the backend logs: wrong key, exceeded quota, retired model, or answer longer to come than `LLM_TIMEOUT_SECONDS` (Ollama on a slow computer). For a retired model, set another one with `GOOGLE_MODEL`, `OPENAI_MODEL`, `ANTHROPIC_MODEL` or `OLLAMA_MODEL` |
| « Le backend n'arrive pas à joindre Ollama » | Start it with `ollama serve` |
| « Le modèle … n'est pas installé dans Ollama » | Run `ollama pull` with the name of the model |
| **Mode démo** | `VITE_API_URL` is empty. This is expected on a site without a backend, and after `npm run build` on your computer |
| « L'adresse du backend semble incorrecte » | `VITE_API_URL` leads to a web page instead of the backend. Check that it starts with `http://` or `https://` |
| « Erreur interne du backend » | Unexpected problem: the details are in the backend logs |
| « Le modèle de recherche n'a pas pu être chargé » | The backend needs Internet access the first time, to download the embedding model |
| « Aucun texte trouvé dans ce document » | The PDF is a scan: run it through a text recognition (OCR) tool first |
| « Ce PDF est protégé par un mot de passe » | Save a copy without the password, and upload it |
| « Je ne trouve pas d'information pertinente » | Check that the document is indexed, and use a complete question. To get more results, lower `MIN_RELEVANCE_SCORE` |

## Installation

**`pip install` fails.** Check that `python3 --version` shows 3.12 or later, and that the virtual environment is activated.

**`npm install` or `npm run dev` fails.** Check that `node --version` shows 22.12 or later.

**You already used an earlier version of the app.** It did not save the list of documents. Empty `data/raw` and `data/vectordb`, except for their `.gitkeep` files, and upload the documents again.

**The first indexing is slow.** The embedding model is being downloaded (about 470 MB). This only happens once.

**A port is already used.** For the backend, start it with `uvicorn app.main:app --reload --port 8001`, and put `VITE_API_URL=http://localhost:8001` in `frontend/.env.development.local`. If the frontend starts on another port than 5173, add its address to `CORS_ORIGINS`.

**A setting has no effect.** Restart the backend after changing `backend/.env`. `CHUNK_SIZE` and `CHUNK_OVERLAP` only apply to the documents indexed from then on. Restart `npm run dev` after changing the frontend settings. On a deployed site, build it again.

## Starting from scratch

To remove all the documents, analyses and search data, stop the backend and empty `data/raw`, `data/processed` and `data/vectordb`, except for their `.gitkeep` files.
