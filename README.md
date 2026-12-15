<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/hero-dark.svg" />
  <img src="docs/readme/hero.svg" width="880" alt="RAG Quiz API — From PDF to five questions" />
</picture>

Turn a PDF into a five-question quiz. Answer each question to see your score and review what you missed.

## Run locally on Windows

Install Python 3.11 and Node.js with npm. Open PowerShell in the project folder.

**1. Set up the backend**

```powershell
py -3.11 -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if (!(Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
notepad backend\.env
```

Add one API key to `backend/.env` using `GOOGLE_API_KEY`, `GROQ_API_KEY`, or `OPENROUTER_API_KEY`. Save the file, then start the server.

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --port 8001
```

**2. Start the frontend** in a second PowerShell window from the same project folder.

```powershell
npm --prefix frontend ci
npm --prefix frontend run dev
```

**3. Take a quiz** at [localhost:5173](http://localhost:5173). Upload a PDF with selectable text (up to 10 MiB). Wait for **Ready**, generate the quiz, then answer all five questions and submit.

The first upload downloads the search model. Quiz generation sends relevant passages to your AI provider and may use credits.

[Explore the API in Swagger UI](http://127.0.0.1:8001/docs)

## Step 7 edge-case checklist

| Try | Expected behavior |
| --- | --- |
| Blank PDF or image-only scan | Processing ends in Failed with a message about missing extractable text and OCR. Generate stays disabled. |
| Empty file, non-PDF, or text renamed to .pdf | The upload is rejected. The browser checks the filename and size, and the API checks the PDF header. |
| PDF larger than 10 MiB | The browser shows the limit. A direct API request receives HTTP 413. |
| All configured providers fail | The API returns HTTP 502 with a retry message. The spinner clears and Generate becomes available again. |
| Three unapproved quizzes | The API returns HTTP 422 with a validation message. No new quiz appears. |
| Double-click Upload, Generate, or Submit | The browser sends one request per action. A concurrent API generation request for the same document receives HTTP 409. |
| Network error during polling | Polling pauses and shows Retry status. Retrying checks the same upload. |
| Network error during submission | The error is shown and your selected answers stay in place for retry. |

## Runtime notes

The quiz API uses port 8001. Its frontend origin is http://localhost:5173.
Run a single backend process for local Qdrant. Upload statuses and answer keys
are in memory and reset on restart. The app is intended for local use and has
no authentication, rate limiting, or data retention policy.

The generator and validator each request multiple document searches in one tool
call. Uvicorn logs the elapsed time for each agent. Provider rate limits,
fallbacks, and quiz retries can increase total latency.
