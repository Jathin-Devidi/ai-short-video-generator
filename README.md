# Multi-Agent Research & Execution Engine

An autonomous LangGraph workflow where four specialized Claude-powered agents
collaborate to turn a topic into a cited, fact-checked executive brief —
with a real self-critique loop that catches and rejects its own mistakes.

```
researcher -> analyst -> writer -> evaluator --pass--> finalize -> END
                 ^                     |
                 '------revise---------'
                 (loops until it passes, or hits max_revisions)
```

## Why this loops back to the Analyst, not the Writer

When the Evaluator rejects a draft, the root cause is usually that the
*synthesis* overreached — not that the Writer phrased something badly. So
the revise edge goes to the Analyst with the Evaluator's itemized feedback
attached, and the Writer re-drafts from the corrected analysis. This is the
detail worth explaining if asked "how does the loop actually work" in an
interview.

## The four agents

| Agent | Model | Job |
|---|---|---|
| Researcher | Haiku (cheap, high-volume) | Tavily search → structured, source-tagged snippets. No synthesis. |
| Analyst | Sonnet | Cross-checks sources, flags single-source claims, extracts key points |
| Writer | Sonnet | Formats the executive brief, every sentence carries a citation |
| Evaluator | Sonnet | Two-layer check: (1) deterministic regex scan for fabricated citation ids, (2) LLM semantic check that citations actually support their claims |

The Evaluator's two-layer design matters: layer 1 catches outright invented
`(S9)`-style citations with zero chance of the model rationalizing a fake
one as fine (see `agents/evaluator.py::_extract_cited_ids` — unit-testable
with no API key). Layer 2 catches the harder case: a *real* citation that
doesn't actually support the claim it's attached to.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # fill in ANTHROPIC_API_KEY and TAVILY_API_KEY
```

Get a free Tavily key at https://tavily.com (1000 searches/month free tier).

## Running it

**Quick CLI test** (no server needed):
```bash
python cli.py "State of solid-state battery commercialization in 2026"
```

**Full stack** (backend + UI):
```bash
uvicorn main:app --reload          # terminal 1
streamlit run app/streamlit_app.py # terminal 2
```

**Direct API call**:
```bash
curl -X POST http://localhost:8000/research \
  -H "Content-Type: application/json" \
  -d '{"topic": "Adoption of on-device LLMs in smartphones", "max_revisions": 2}'
```

## Measuring the resume-bullet claims for real

Don't just assert "80% faster" and "verifiable citation accuracy" — measure
them:

```bash
python eval.py
```

This runs a small held-out set of topics through the full pipeline and
writes `eval_results.json` with: pass rate, average revision passes needed,
number of phantom citations the deterministic layer actually caught, and
wall-clock time per brief. Time yourself doing the same research manually
for one or two of the eval topics and compare — that's your real "reduces
report generation time by X%" number, not a guess.

Edit `EVAL_TOPICS` in `eval.py` to use your own set. Keep it small (5–10
topics) since each run costs real API calls.

## Project structure

```
research-engine/
├── agents/
│   ├── state.py       # shared TypedDict state passed through the graph
│   ├── llm.py          # Claude API wrapper, per-agent model selection
│   ├── researcher.py    # Tavily search -> structured sources
│   ├── analyst.py       # synthesis + cross-checking
│   ├── writer.py        # executive brief drafting
│   └── evaluator.py      # citation verification + pass/fail routing
├── graph.py             # LangGraph wiring + the self-critique loop
├── main.py              # FastAPI backend
├── cli.py                # quick local test runner
├── eval.py               # generates real metrics for your resume claims
├── app/streamlit_app.py  # demo UI
├── requirements.txt
└── .env.example
```

## Known scope cuts (mention these if asked — they show you understand tradeoffs)

- **Synchronous backend**: a run blocks the HTTP request for 30–90s. A
  production version would return a job id immediately and stream
  node-by-node progress over a websocket.
- **No caching**: identical topics re-run the full pipeline (and cost)
  every time. Worth adding a cache keyed on topic + revision count.
- **CORS wide open** (`allow_origins=["*"]`) — fine for a local demo, not
  for anything deployed.
- **Single revision loop shape**: only the Analyst→Writer→Evaluator segment
  re-runs on rejection; the Researcher never re-searches even if the
  Evaluator's real complaint is "the sources themselves are thin." A fuller
  version could route back to the Researcher for topic-specific cases.

## Next steps if you want to extend it

- Swap the Streamlit UI for a React frontend (matches your existing stack)
- Add streaming so the UI shows each agent's output as it completes, not
  just the final result
- Add a second Tavily call scoped to just the unsupported claims the
  Evaluator flags, so a revision pass can pull in new sources instead of
  only re-synthesizing the ones it already has
