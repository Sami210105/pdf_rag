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
