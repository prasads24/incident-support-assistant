# Incident Support Assistant

A portfolio demo that answers production-support incident questions **only from synthetic runbooks**, with a citation on every passage and an explicit "I don't have a good match" response for weak matches.

> All incidents and runbooks are fully synthetic, modelled on general production-support work. No proprietary material from any employer or client system is included. This is a demo, not a production deployment.

## Why

In production support the fix usually already exists in a runbook; the cost is finding the right one under time pressure. This project explores how far transparent lexical retrieval (BM25) plus extractive, cited answers gets you — and measures where it fails.

## Try it

```bash
python3 src/assistant.py "disk full, writes failing with no space left on device"
python3 src/assistant.py "How do I book a meeting room?"   # abstains: out of scope
```

Or open `demo.html` in a browser for the interactive version (same corpus and ranking logic, runs entirely client-side).

## How it works

- `data/runbooks.json` — 12 synthetic runbooks × Symptoms/Checks/Fix/Escalate = 48 chunks.
- `src/assistant.py` — BM25 retrieval; answers assemble Checks/Fix/Escalate passages from the best-matching runbook, each cited like `[RB-002 · Disk full on application server · Fix]`. Below a score threshold it abstains instead of guessing. No external APIs or keys.
- `src/evaluate.py` — measures retrieval and abstention on held-out questions.
- `tests/` — sanity tests (cited answer, out-of-scope abstention).

## Measured results (held-out questions)

32 in-scope + 8 out-of-scope questions, written after the corpus and not used for tuning:

| Metric | Result |
|---|---|
| Top-1 runbook accuracy | 84.4% |
| Recall@3 | 90.6% |
| MRR | 0.880 |
| Out-of-scope abstention | 50.0% |

Full analysis, failure cases and improvement plan: [`docs/evaluation_report.md`](docs/evaluation_report.md). Interview narrative: [`docs/interview_talking_points.md`](docs/interview_talking_points.md).

Reproduce: `python3 src/evaluate.py` (writes `docs/evaluation_results.json`).

## Limitations

Small synthetic corpus; keyword retrieval struggles with vague reports; abstention threshold is uncalibrated (see report); extractive answers cannot synthesise across runbooks. Next steps: hybrid BM25 + embeddings, calibrated scope detection, clarifying questions for ambiguous reports.
