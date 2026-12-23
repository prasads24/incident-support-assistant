# Interview Talking Points — Incident Support Assistant

## The problem (30-second version)

"In production support, the fix for most incidents already exists in a runbook — the cost is finding the right one under time pressure, especially at 3 a.m. I built a demo assistant that answers incident questions only from runbook passages, cites every statement, and says plainly when it has no good match. I used fully synthetic runbooks modelled on general production-support work, so nothing proprietary is in it, and I measured it on held-out questions instead of just demoing the happy path."

## Architecture in plain language

- 12 synthetic runbooks, each with Symptoms / Checks / Fix / Escalate sections, split into 48 chunks.
- BM25 lexical retrieval ranks chunks against the question — the same family of ranking search engines used for decades, no API keys or external services.
- Answers are **extractive**: the assistant returns the Checks, Fix and Escalate passages from the best-matching runbook with citations like `[RB-002 · Disk full · Fix]`. It cannot invent steps.
- A score threshold makes it **abstain** on weak matches and ask for symptom details instead of guessing.
- The web demo runs the same corpus and ranking logic in the browser; the Python CLI and evaluation script are in the repository.

## Why these design choices (support experience talking)

- **Citations on every answer:** on a live incident you must be able to verify a step before running it on production. An uncited confident answer is a liability.
- **Abstention over guessing:** the most dangerous support tool is one that always answers. A wrong-but-confident fix (deleting data to free disk, killing the wrong job) is worse than "I don't know, escalate."
- **Checks before Fix:** runbooks that jump straight to remediation cause second incidents. The answer format forces diagnosis first, then fix, then escalation criteria.
- **Escalate section always shown:** knowing when to stop and hand over is a core support skill; the assistant surfaces it every time.

## Evaluation approach and headline numbers

- 32 held-out in-scope questions written after the corpus, never used for tuning, plus 8 out-of-scope questions to test abstention. Several questions are deliberately vague, like real incident reports.
- Top-1 accuracy **84.4%**, Recall@3 **90.6%**, MRR **0.880**.
- Abstention on out-of-scope questions only **50.0%** — the honest weak spot, analysed in the report.

## Honest limitations

- Small synthetic corpus; real runbook estates are larger and messier.
- BM25 is keyword-based: vague reports ("everything is slow") and paraphrases miss.
- Extractive answers can't combine guidance across runbooks.
- 40 evaluation questions expose failure modes but don't support tight statistical claims.
- This is a portfolio demo, not a production deployment; no time-saved or outcome claims.

## Likely follow-ups, with answer outlines

**"Why not just use an LLM / RAG with embeddings?"**
Embeddings would likely improve paraphrase handling — that's my first listed improvement, as hybrid BM25 + vector search. I started lexical because it's transparent, free, reproducible, and its failures are easy to diagnose. The citation and abstention design carries over unchanged to a RAG version; generation would need grounding checks so every claim maps to a cited passage.

**"How would you stop it hallucinating in production?"**
Keep answers extractive or verify generated sentences against retrieved passages; require citations; abstain below a calibrated threshold; log questions, retrieved chunks and scores for audit; and keep a human approving any destructive step.

**"Your abstention is only 50%. Isn't that a failure?"**
It's the most useful finding. BM25 scores aren't calibrated, and generic words in HR-type questions matched runbook text. Fixes: calibrate the threshold on a separate dev set, add a scope classifier, or use embedding similarity which separates topics better. The failure is bounded — it returns visibly irrelevant cited text, not fabricated instructions.

**"How would you evaluate answer quality, not just retrieval?"**
Human rating of usefulness/correctness on a sample, task-based tests (can an engineer resolve a simulated incident faster with it?), and tracking override/escalation rates. Retrieval metrics are the first gate, not the whole story.

**"What would you build next?"**
Hybrid retrieval, clarifying questions when top candidates are close, feedback capture from engineers to grow the held-out set, and integration with ticketing so answers attach to the incident record with citations.

**"What did your support background change in the design?"**
Diagnosis-before-fix ordering, escalation criteria in every answer, abstention instead of confident guessing, and evaluating with vague real-world phrasing rather than clean textbook questions.
