<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/hero-dark.svg" />
  <img src="docs/readme/hero.svg" width="880" alt="RAG Quiz API — From PDF to five questions" />
</picture>

Upload a PDF with selectable text and get **five multiple-choice questions**. A second agent checks the questions against passages from the same document. Submit your answers to see your score and the correct choice for each question.

The FastAPI backend includes [Swagger UI](http://127.0.0.1:8000/docs) for trying the entire workflow.

[Windows setup](#setup-on-windows) · [Try the API](#try-the-api) · [How it works](#how-it-works) · [Smoke tests](#smoke-tests)

## Setup on Windows

Run in PowerShell from the repository root with Python 3.11 installed.

```powershell
py -3.11 -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\backend\.venv\Scripts\python.exe -m pip check
if (!(Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
notepad backend\.env
```

Set at least one provider key in `backend/.env`. The backend tries configured providers in order.

| Provider | Environment variable |
| --- | --- |
| Gemini | `GOOGLE_API_KEY` or `GEMINI_API_KEY` |
| Groq | `GROQ_API_KEY` |
| OpenRouter | `OPENROUTER_API_KEY` |

Shell variables take precedence. Keep `.env.example` blank and run `git check-ignore backend/.env` to verify that Git ignores your keys.

**Data and cost** — Embeddings run locally on the CPU. The first upload downloads MiniLM from Hugging Face. Quiz generation and review send retrieved passages to configured model providers and may consume credits.

Start one server from the repository root.

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

## Try the API

Open [Swagger UI](http://127.0.0.1:8000/docs), expand each route and select **Try it out**. Replace the placeholders below with IDs from your own responses.

| Step | Route | What to do |
| --- | --- | --- |
| 1 | `POST /upload` | Choose a PDF up to 10 MiB in the `file` field. Copy `doc_id` from the HTTP 202 response. |
| 2 | `GET /status/{doc_id}` | Repeat while the status is `processing`. Continue at `ready`. If it says `failed`, read `error`. |
| 3 | `POST /generate-quiz` | Send the first body below. Save `quiz_id` and choose one option per question. The server keeps the answer key private until grading. |
| 4 | `POST /submit` | Send the second body with your five letters in question order. The response includes `score`, `total`, `percentage` and per-question `results`. |

**Generate a quiz**

```json
{"doc_id":"<document UUID>"}
```

**Submit answers**

```json
{"quiz_id":"<quiz UUID>","answers":["A","B","C","D","A"]}
```

## How it works

1. [Ingestion](backend/ingestion.py) extracts text page by page with PyMuPDF. It splits text into chunks of up to 700 characters with up to 100 characters of overlap, retaining the document ID and page number.
2. [Retrieval](backend/vector_store.py) uses MiniLM embeddings and local Qdrant search. The [agent tool](backend/agents.py) rejects requests for a different document ID.
3. [LangGraph](backend/graph.py) requires both agents to retrieve evidence. The validator checks for unsupported answers, ambiguous choices and repeated facts. Rejected drafts go back with feedback for up to three attempts in total. Review can still miss factual errors.
4. [FastAPI](backend/main.py) stores the approved answer key in memory and compares submitted letters directly. Grading needs no model call.

### Local limits and recovery

- **Scanned pages** need OCR before upload. A PDF without extractable text fails ingestion.
- **HTTP 409** means the document is not ready. Check its status. **HTTP 422** during generation can mean all three attempts failed review. Read the response detail to distinguish this from invalid input.
- **Restarts** clear document statuses and quiz keys. Upload again to obtain a usable ID. Indexed passages persist in `qdrant_data/` even after the temporary PDF is deleted.
- **One process** can use the local Qdrant directory at a time. Stop the server before running indexing tests. Browser requests from `http://localhost:5173` are allowed.

## Smoke tests

To check quiz parsing and validation without provider calls, run this from the repository root.

```powershell
.\backend\.venv\Scripts\python.exe -m backend.test_quiz_generator --checks-only
```

### Verify providers

Run all three independently or select one. Live requests may consume provider credits.

```powershell
.\backend\.venv\Scripts\python.exe -m backend.test_providers
.\backend\.venv\Scripts\python.exe -m backend.test_providers gemini
.\backend\.venv\Scripts\python.exe -m backend.test_providers groq
.\backend\.venv\Scripts\python.exe -m backend.test_providers openrouter
```

- Check for PASS on each selected provider. The script validates one record_number call with integer 7. It never uses fallback.
- SKIP means a missing key. FAIL means a request error or unexpected tool call. Either gives a nonzero exit code.
- Run `git check-ignore backend/.env` and expect the local file path.

### Client usage

Import `get_llm` from `backend.llm` from the repository root. Call `get_llm()` for chat or `get_llm(tools=[...])` to bind tools before composing the chain. Configured clients run in Gemini, Groq, OpenRouter order. Missing keys are skipped. Invocation exceptions trigger fallback. An incorrect answer returned without an exception does not trigger fallback.

Model IDs are in backend/config.py. OpenRouter uses ChatOpenAI with https://openrouter.ai/api/v1.
Gemini also accepts GEMINI_API_KEY when GOOGLE_API_KEY is blank or absent.
OpenRouter uses openrouter/free to select an available free model compatible with the requested tools. Model selection and availability can vary.

### PDF ingestion

From the repository root, run the smoke test with a generated sample PDF.

```powershell
.\backend\.venv\Scripts\python.exe -m backend.test_ingestion
```

To use a PDF with selectable text, supply its path and a search query.

```powershell
.\backend\.venv\Scripts\python.exe -m backend.test_ingestion "C:\path\to\sample.pdf" --query "What is the main topic?"
```

The first run downloads the MiniLM model from Hugging Face. The test rejects a blank PDF, indexes two PDFs, and prints matching chunks and page numbers for each document ID. It writes test chunks to the local qdrant_data directory.

Use ingest_pdf(path) from backend.ingestion to get a new document ID and retrieve(query, doc_id, k=4) from backend.vector_store to search within it. PDFs with no text layer need OCR before ingestion. Run one backend process per Qdrant data directory.

### Generate a quiz without agent review

From the repository root, run the live smoke test with the API keys from setup.

```powershell
.\backend\.venv\Scripts\python.exe -m backend.test_quiz_generator
.\backend\.venv\Scripts\python.exe -m backend.test_quiz_generator "C:\path\to\sample.pdf"
```

Use --checks-only to test JSON parsing and structural validation without calling an LLM. Run the live test when no other process is using the local Qdrant data directory.

Call generate_quiz(doc_id) from backend.quiz_generator after ingesting a PDF. It combines and deduplicates excerpts from four searches, requests five questions in a single generation step, and raises ValueError if the returned JSON fails validation.

### Run the two-agent quiz workflow

From the repository root, run with the built-in sample or a PDF of your choice.

```powershell
.\backend\.venv\Scripts\python.exe -u -m backend.test_graph
.\backend\.venv\Scripts\python.exe -u -m backend.test_graph "C:\path\to\sample.pdf"
```

The script prints rag_agent and validator when they start. It prints the quiz
after approval. Look for valid: True and an attempt count from one to three.
If the validator rejects every attempt, the script prints the final feedback
and exits with code 1. Use the configured API keys and run one process per
local Qdrant directory.

## Run the React frontend

Start the FastAPI server from the repository root in one PowerShell window.

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

In a second window, run the following from the repository root.

```powershell
npm --prefix frontend ci
npm --prefix frontend run dev
```

Open http://localhost:5173. Upload a PDF, wait for Ready, and generate the
quiz. Select a choice for each of the five questions to enable Submit answers.
Results show your score and mark each answer as correct or incorrect.

Run npm --prefix frontend run build to check the production bundle. The
frontend defaults to http://localhost:8000 for API requests. Set VITE_API_URL
before running Vite if your backend uses another URL.
