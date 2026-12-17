# Azure AI Document Summarizer

A web app that reads a **PDF, DOCX or TXT** document and returns a short **summary with key points**
(English or Polish), runs automatic quality checks and exports the result as TXT or PDF.
Built for the *Azure AI* course (Silesian University of Technology) by Robert Adamek, Bartosz Orawiec
and Albert Nakielski.

## How it works

```
Upload ──► Extract text ──────────────► Summarize ───────────────► Check & export
Gradio     PDF  : Document Intelligence   Azure OpenAI model in      4 quality checks,
           DOCX : python-docx             a Microsoft Foundry        TXT / PDF download
           TXT  : UTF-8 / Windows-1250    project (prompt + fixed
                                          format; long files are
                                          split and combined)
```

| Part | Azure service | Notes |
|---|---|---|
| Text from PDF (also scans) | Azure AI Document Intelligence, `prebuilt-read` | Billed per page, free tier 500 pages/month |
| Summary and key points | Azure OpenAI model deployed in a Microsoft Foundry project | Billed per token, output capped by `MAX_OUTPUT_TOKENS` |
| Hosting | Azure Container Apps + Azure Container Registry | Region: Sweden Central (data stays in the EU) |
| Sign-in | Microsoft Entra ID (`DefaultAzureCredential`) | No model key in the code |
| Delivery | GitHub Actions | Tests, then build and deploy on every push to `main` |

## What is new compared with the first prototype

- **Long documents**: files above `SINGLE_PASS_CHARS` are split into parts, each part is reduced to
  facts, and the facts are combined into one summary (map-reduce).
- **Real errors instead of empty results**: readers raise clear messages (unsupported type, empty file, too large).
- **Fourth quality check**: every number in the summary must also occur in the source (catches invented numbers).
- **English interface**, summary language selectable (English / Polish).
- **No key required for the model**; the Document Intelligence key is optional (Entra ID also works).
- **Automated tests** (`pytest`) and a CI job that runs them before every deployment.
- Smaller Docker image running as a non-root user.

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # then fill in your endpoints
az login                                               # local sign-in used by DefaultAzureCredential
python app.py                                          # opens on http://localhost:8000
```

Your user needs the **Azure AI User** role on the Foundry resource (and **Cognitive Services User** on
Document Intelligence if you do not use a key). Try the files in `data/samples/`.

## Tests

```bash
pip install -r requirements-dev.txt
pytest -q
```

The tests run offline (no Azure needed): chunking, map-reduce flow with a fake model, quality checks, readers, exports.

## Quality checks (10 points each, 40 in total)

| Check | What it looks at |
|---|---|
| Length | Summary is 5-40% of the original |
| Repetition | No word (4+ letters) repeated more than 3 times |
| Key information | Dates, proper names and at least 2 sentences, if the source has them |
| Numbers found in source | Every number in the summary occurs in the source |

**They do not prove the summary is true.** A model can combine correct numbers into a wrong total
(we saw this in testing: two amounts added into a "5 MNOK" total that also included another contract).
Always compare important results with the original.

## Tester app

`python tester_app.py` opens a second page (http://localhost:7862) that shows the summary and the four checks and
exports a full TXT report. See [CHANGELOG.md](CHANGELOG.md) for what changed since the first prototype.

## Known limitations

- Output differs between runs (generative model).
- Very long documents lose detail because they are reduced in two steps.
- Tables and images inside DOCX files are not read.
- Only public or synthetic documents should be uploaded unless you have permission and safeguards.

## Configuration

See `.env.example`. Deployment steps: **[DEPLOYMENT.md](DEPLOYMENT.md)**.

## Project structure

```
app.py               Gradio interface (port 8000)
tester_app.py        Quality tester with TXT report (port 7862)
docsum/              config, Azure clients, readers, summarizer, quality checks, exporters, pipeline
tests/               pytest tests (offline)
data/samples/        synthetic example files
fonts/               DejaVu fonts (Polish characters in PDF export)
.github/workflows/   test + deploy pipeline
```
