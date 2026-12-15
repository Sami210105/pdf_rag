# RAG Quiz App

Step 1 sets up the Python backend and model clients. The frontend directory is reserved for React + Vite. No server or quiz workflow is started yet.

## Setup on Windows

Run in PowerShell from the repository root with Python 3.11 installed.

```powershell
py -3.11 -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\backend\.venv\Scripts\python.exe -m pip check
if (!(Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
notepad backend\.env
```

Fill in GOOGLE_API_KEY, GROQ_API_KEY and OPENROUTER_API_KEY in backend/.env. Save the file locally. Existing shell variables take precedence. Git ignores the local file. Keep .env.example blank.

## Verify providers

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

## Client usage

Import `get_llm` from `backend.llm` from the repository root. Call `get_llm()` for chat or `get_llm(tools=[...])` to bind tools before composing the chain. Configured clients run in Gemini, Groq, OpenRouter order. Missing keys are skipped. Invocation exceptions trigger fallback. An incorrect answer returned without an exception does not trigger fallback.

Model IDs are in backend/config.py. OpenRouter uses ChatOpenAI with https://openrouter.ai/api/v1.
Gemini also accepts GEMINI_API_KEY when GOOGLE_API_KEY is blank or absent.
OpenRouter uses openrouter/free to select an available free model compatible with the requested tools. Model selection and availability can vary.

## Step 2 PDF ingestion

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

## Step 3 Generate a quiz

From the repository root, run the live smoke test with the API keys from Step 1.

```powershell
.\backend\.venv\Scripts\python.exe -m backend.test_quiz_generator
.\backend\.venv\Scripts\python.exe -m backend.test_quiz_generator "C:\path\to\sample.pdf"
```

Use --checks-only to test JSON parsing and structural validation without calling an LLM. Run the live test when no other process is using the local Qdrant data directory.

Call generate_quiz(doc_id) from backend.quiz_generator after ingesting a PDF. It combines and deduplicates excerpts from four searches, requests five questions in a single generation step, and raises ValueError if the returned JSON fails validation.

## Step 4 Run the two-agent quiz workflow

From the repository root, run with the built-in sample or a PDF of your choice.

```powershell
.\backend\.venv\Scripts\python.exe -u -m backend.test_graph
.\backend\.venv\Scripts\python.exe -u -m backend.test_graph sample.pdf
```

The script prints rag_agent and validator when they start. It prints the quiz
after approval. Look for valid: True and an attempt count from one to three.
If the validator rejects every attempt, the script prints the final feedback
and exits with code 1. Use the configured API keys and run one process per
local Qdrant directory.
