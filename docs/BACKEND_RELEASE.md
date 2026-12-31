# BriefReady backend | Round 2

Run from the repository root. The backend uses the existing API contract and evaluation corpus.

## Windows quick start

Use Python 3.11. These PowerShell commands install the lightweight dependencies, verify the build, then start the API.

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r backend/requirements-lock.txt
.venv\Scripts\python.exe -m backend.launch --verify
.venv\Scripts\python.exe -m backend.launch --rules-only
```

Open http://127.0.0.1:8000/docs. In another terminal run `.venv\Scripts\python.exe eval/live_check.py` to verify offline fallback, source offsets and budget edits over HTTP. On Linux or macOS use python3.11 and .venv/bin/python instead.

## Local model setup

Stop the rules-only server. Model weights and Ollama are separate installations. Prepare them before the demo with internet access. Install Ollama, ensure its local service is running, then use these commands. For an existing offline model directory, set BRIEFREADY_EMBEDDING_MODEL to its absolute path and skip the snapshot download.

```powershell
.venv\Scripts\python.exe -m pip install -r backend/requirements-ml.txt
.venv\Scripts\python.exe -c "from huggingface_hub import snapshot_download; snapshot_download('sentence-transformers/all-MiniLM-L6-v2', revision='1110a243fdf4706b3f48f1d95db1a4f5529b4d41', allow_patterns=['*.json','*.txt','model.safetensors'])"
ollama pull qwen2.5:1.5b-instruct
.venv\Scripts\python.exe -m backend.launch --warmup
```

Wait for both warmup flags and the Uvicorn ready message. In the second terminal run `.venv\Scripts\python.exe eval/live_check.py --full`. This checks for a generated question with an example ID. Send mode full in /review to use retrieval and local generation. The default request mode is rules_only.

## Reproduce results

Use the virtual environment Python for the following commands. Run benchmarks separately from live traffic.

```text
python -m backend.launch --verify
python eval/contrast_review.py
python eval/retrieval_probes.py --semantic
python eval/run_eval.py --split dev --modes rules_only,rules_ml,full
python eval/approval_replay.py
```

The ZIP includes only 15 development cases in eval/dev_cases.json. The original repository uses its unchanged data/eval/eval_spec.json. The semantic probe and full benchmark need local models. See eval/results/release for measurements. Times vary across devices. The A/B/C benchmark warms models before timing individual requests.

## Frontend handoff

- GET /health reports availability. A reachable Ollama service alone does not confirm the requested weights are installed.
- POST /review receives the original text, ordered replies, request ID and revision. Show exact quotes, suspended decisions and at most five questions. Ignore stale responses. Convert Unicode code-point offsets before slicing JavaScript strings.
- POST /check verifies current evidence, edited items and revisions. A passing result can still carry NEEDS_HUMAN_APPROVAL. Require explicit approval before copying any commitment.
- The optional Python receipt preview in backend/app/engine/gateway.py is demonstrated by eval/approval_replay.py. The HTTP contract does not expose it. No browser integration or deployment is included.
- BM25 and MiniLM rank local question examples using reciprocal rank fusion. Examples guide question wording only. The generator may retain templates for conflicts, special decisions, unavailable models or insufficient remaining time. The generation stage has a 4.95-second budget. Startup, embeddings and HTTP overhead are separate.
