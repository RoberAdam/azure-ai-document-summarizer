# From the first prototype to this version

The first prototype ("AI Document Insight Assistant", Polish interface) became **Azure AI Document Summarizer**.

| First prototype | This version |
|---|---|
| Polish interface and Polish code comments | English everywhere; summary language selectable (English / Polish) |
| `app.py` with UI, prompt, export and tests mixed together | `app.py` (UI) + `docsum/` package (config, clients, readers, summarizer, quality, exporters, pipeline) |
| `azure_client.py`, `document_reader.py` | `docsum/azure_clients.py`, `docsum/readers.py` |
| `test_simple.py` (3 checks, 30 points) | `docsum/quality.py` (4 checks, 40 points, incl. number check) |
| `test_app.py` (tester, port 7862) | `tester_app.py` (same idea, same port) |
| Whole document in one request | Long documents split, processed in parallel, combined |
| Readers returned an empty string on errors | Readers raise clear messages |
| No automated tests | 16 pytest tests + CI job |
| Docker image ran as root | Non-root user |
| Deploy workflow with fixed names | Tests first, names from repository variables |
