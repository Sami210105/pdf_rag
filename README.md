# PDF Quiz

Upload a PDF, answer five multiple-choice questions, and see which answers you missed. A second AI agent checks each question against the document before you take the quiz.

![PDF Quiz upload screen with a file picker and Generate quiz button](docs/readme/preview.jpg)

## Run locally on Windows

Use Python 3.11 and Node.js 22.12+ with npm. Open PowerShell in the project folder.

**1. Set up the backend**

```powershell
py -3.11 -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install --upgrade pip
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

**3. Take a quiz** at [localhost:5173](http://localhost:5173). Choose a PDF (up to 10 MiB), click **Upload PDF**, then select **Generate quiz** when the status shows **Ready**.

The first upload downloads the search model. Quiz generation sends relevant passages to your AI provider and may use credits.

## Tables, scans, and flowcharts

- **Tables with selectable text** are picked up automatically when the table layout is detected. Each indexed row includes its column headings.
- **Scanned pages** use local OCR when English Tesseract language data is available. Install Tesseract or set `TESSDATA_PREFIX` to the folder containing `eng.traineddata`. The backend attempts OCR on up to 30 image-only pages per PDF.
- **Flowcharts and scanned table structure** are optional. Add `PDF_VISION_ENABLED=true` and a Gemini key to `backend/.env`, then restart the server. This sends images of up to eight candidate pages per PDF to Gemini during upload and may use credits. Visual extraction can miss cells or misread arrows. Check important answers against the PDF.

Re-upload existing PDFs to index them with these features.

## How it works

![React uploads the PDF. FastAPI indexes its text in Qdrant. Two agents generate and check the quiz, then FastAPI grades your answers.](docs/readme/workflow.jpg)

The validator can send a draft back for revision, with up to three attempts in total. The server logs show how long each agent takes.

Run one backend process locally. Restarting clears upload statuses and answer keys, but indexed passages remain in Qdrant. The [API](http://127.0.0.1:8001/docs) has no authentication.

<details>
<summary>Optional retrieval check with RAGAS</summary>

Use your own PDF and an answer you verified in it. For example, if your notes cover the solar system, run this from the project folder.

```powershell
.\backend\.venv\Scripts\python.exe -m backend.evaluate_rag notes.pdf --question "Which planet is closest to the Sun?" --reference "Mercury" --k 4
```

RAGAS uses a temporary index and sends the passages and reference answer to the judge. Context Precision ranges from 0 to 1. Higher scores mean useful passages ranked closer to the top.

Quiz generation and evaluation try OpenRouter, Gemini, then Groq, skipping missing keys. Restart the backend after changing keys.

</details>

## Evaluation results

**Context Precision@4** measures whether useful excerpts are ranked ahead of
less useful ones among the first four retrieved chunks. The judge compares
those chunks with a reference answer checked against the paper. This is a
retrieval metric. Quiz correctness, recall, and generalization to other PDFs
require separate measurements.

All three questions used the same local Visual Place Recognition paper and
OpenRouter as judge.

| Evaluation question | Reference answer | Context Precision@4 |
| --- | --- | ---: |
| What does Visual Place Recognition determine from a query image? | It determines where a picture was taken by comparing the query image to a database of geotagged images. | 0.833 |
| How much did Matchformer improve Recall@1 on the SF-XL Night dataset? | Matchformer improved Recall@1 by 9%. | 1.000 |
| How many top predictions did the paper re-rank for each query in its latency comparison? | The paper re-ranked the top 100 predictions per query. | 0.250 |
| **Mean across three questions** | | **0.694** |

The VPR question returned the relevant page first, but two of its four excerpts
came from the bibliography. Reproduce the check with your local copy of the
paper. The sample PDF is not included in the repository.

```powershell
.\backend\.venv\Scripts\python.exe -m backend.evaluate_rag sample.pdf --question "What does Visual Place Recognition determine from a query image?" --reference "It determines where a picture was taken by comparing the query image to a database of geotagged images." --k 4
```

## Audit notes

- The browser flow, upload validation, quiz response schema, and grading were
  verified. The initial quiz response omits the answer key.
- The dependency checks found no known advisories in the installed versions
  after upgrading the virtual environment's pip. Results can change as
  advisory databases and dependency versions change.
- Retrieval can surface bibliographies and tables alongside useful text. The
  agent is prompted to exclude bibliography material, but vector search itself
  does not identify or filter that section.
- This is a local, single-process application. There are no access controls,
  rate limits, or retention controls. Document statuses and grading keys are
  held in memory while indexed PDF excerpts persist on disk.
- The RAGAS judge is an LLM and may disagree with human labels. The evaluation
  uses the pinned RAGAS release's legacy LangChain adapter, which emits a
  deprecation warning.
