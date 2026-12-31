# Architecture

ContratLens FR answers questions about contracts with RAG (retrieval augmented generation): it searches the relevant passages of the documents, then asks an LLM to answer from them.

```
┌──────────────┐  HTTP   ┌──────────────┐      ┌──────────────────────────┐
│   Browser    │────────►│   FastAPI    │─────►│ LLM: Gemini, OpenAI,     │
│  React app   │◄────────│   backend    │◄─────│ Anthropic or Ollama      │
└──────────────┘         └──────┬───────┘      └──────────────────────────┘
                                │
              ┌─────────────────┼──────────────────┐
              ▼                 ▼                  ▼
        data/raw            SQLite             ChromaDB
     uploaded files   documents, analyses   passages, vectors
```

## Backend (`backend/app`)

| File | Role |
|------|------|
| `main.py` | Creates the app, checks the documents at startup |
| `core/config.py` | Every setting, read from the environment or `backend/.env` |
| `core/errors.py` | Expected failures, whose message is shown to the user |
| `api/status.py` | State of the backend, used by the frontend to show its notices |
| `api/upload.py`, `api/documents.py` | Upload, list and indexing of the documents |
| `api/chat.py`, `api/analysis.py` | Questions and structured analysis |
| `services/parser_service.py` | Text of PDF and DOCX files, tables included |
| `services/chunk_service.py` | Splits the text into passages |
| `services/embed_service.py` | Turns the passages into vectors, locally |
| `services/retrieval_service.py` | Stores and searches the passages in ChromaDB |
| `services/indexing_service.py` | Runs the four steps above for a document |
| `services/llm_service.py` | Calls the configured LLM provider |
| `services/qualification_service.py` | Structured analysis of a contract |
| `services/store.py` | Documents and analyses, in SQLite |

## Indexing

1. **Parsing.** PDF pages keep their number. DOCX files do not store page breaks, so their sources have no page.
2. **Splitting.** Headings start a new section. They are recognized by their text, such as « ARTICLE 4 - LIVRABLES », « Annexe A » or « 3. CRITÈRES D'ÉVALUATION », or by their Word style (heading 1 or 2). What comes before the first one becomes « Préambule ». A table of contents is kept apart as « Sommaire », otherwise its lines would take the place of the articles in the search results. A title directly followed by another one is attached to it: « TITRE II › ARTICLE 4 ». Sections longer than `CHUNK_SIZE` words are cut into passages that overlap by `CHUNK_OVERLAP` words.
3. **Embedding.** The default model, `multilingual-e5-small`, was chosen for French. On 15 questions about the demo contracts, it finds a right passage among the first 5 for all of them. The English model used before found 11, and its scores were below the relevance threshold for all but one.
4. **Storage.** Each embedding model has its own ChromaDB collection, as vectors of different models cannot be compared.

A document goes through the statuses `uploaded`, `processing`, then `indexed` or `failed`, with an `error_message` that says why in the last case. If the backend stops during an indexing, the document is marked as `failed` at the next start, and can be indexed again.

## Questions

1. The `TOP_K_RETRIEVAL` closest passages are retrieved, and those below `MIN_RELEVANCE_SCORE` ignored. If none is left, the app says so without calling the LLM.
2. The LLM gets these passages, the last `CHAT_HISTORY_MESSAGES` messages and the question. It is asked to answer from the passages only, and to cite them.
3. The answer is returned with its sources. « Confiance » is the average relevance of the passages, not a guarantee that the answer is right.

`MIN_RELEVANCE_SCORE` depends on the model. The scores of E5 models are all high: about 0.8 and above for a good passage, and still 0.75 to 0.79 for a question unrelated to the contracts. The threshold is therefore only a first filter, and the instructions given to the LLM do the rest.

## Analysis

The text of the contract, up to `ANALYSIS_MAX_CHARS` characters, is sent to the LLM in a single request that asks for a JSON object. Each extracted item is validated separately, so a malformed one does not lose the others. The result is saved, and shown again when the page is reopened.

The qualification score measures how complete the contract looks: 0.5, plus 0.2 if deliverables were found, 0.1 for risks and 0.1 for mandatory documents, minus 0.1 if more than three pieces of information are missing.

## Frontend (`frontend/src`)

| File | Role |
|------|------|
| `utils/config.js` | The settings, read from the `VITE_` variables |
| `utils/api.js` | API client, and error messages |
| `components/BackendStatusProvider.jsx` | Checks the state of the backend every 30 seconds |
| `components/BackendNotice.jsx` | Explains what is missing: demo mode, backend offline, LLM not configured |
| `pages/` | Home, upload, documents, chat, analysis |
