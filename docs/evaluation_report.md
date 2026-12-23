# Evaluation Report — Incident Support Assistant

*Synthetic-data portfolio demo. Not deployed in production. All numbers below are measured by `src/evaluate.py` and reproducible with one command.*

## Setup

- **Corpus:** 12 fully synthetic runbooks (batch failure, disk full, stuck job, service start failure, DB connection pool, TLS expiry, queue backlog, failed deployment, log rotation, clock skew, high CPU, missed schedule), each split into Symptoms / Checks / Fix / Escalate sections = 48 retrievable chunks.
- **Retriever:** BM25 lexical retrieval over chunks. Answers are extractive: the assistant returns Checks/Fix/Escalate passages from the best-matching runbook, each with a citation. No generative model is used, so the assistant cannot state anything that is not in a cited passage.
- **Abstention:** if the top BM25 score is below a fixed threshold (2.2), the assistant declines to answer and asks for symptom details instead of guessing.
- **Held-out set:** 32 in-scope questions plus 8 out-of-scope questions, written after the corpus was finished. They were not used to build or tune the corpus or the threshold. Several in-scope questions are deliberately vague or ambiguous, the way real incident reports often are.

## Measured results

| Metric | Result |
|---|---|
| Top-1 runbook accuracy (in-scope) | **84.4%** (27/32) |
| Recall@3 (correct runbook in top 3) | **90.6%** |
| Mean reciprocal rank (MRR) | **0.880** |
| In-scope questions answered (not abstained) | 100.0% |
| Out-of-scope questions correctly abstained | **50.0%** (4/8) |

## Failure cases (top-1 misses)

| Held-out question | Expected | Retrieved top 3 | Top score |
|---|---|---|---|
| A job has been running for six hours, normally takes twenty minutes, and logs stopped | RB-003 | RB-007, RB-009, RB-003 | 6.57 |
| The job is not running and the business is waiting, what happened? | RB-012 | RB-003, RB-012, RB-005 | 7.48 |
| Everything is slow and timing out since this morning | RB-005 | RB-011, RB-001, RB-002 | 3.25 |
| The application is down after last night's change | RB-008 | RB-009, RB-012, RB-004 | 3.96 |
| Nothing ran overnight and reports are missing | RB-012 | RB-001, RB-008, RB-006 | 8.97 |

Patterns: vague symptom reports ("everything is slow", "the application is down") lack the discriminating keywords BM25 needs, and near-neighbour runbooks (stuck job vs missed schedule vs batch failure) share vocabulary. In 3 of the 5 misses the correct runbook was still in the top 3, which is why Recall@3 exceeds top-1 accuracy — a UI that shows the top 3 candidate runbooks with citations would cover most of these.

## False answers on out-of-scope questions

| Out-of-scope question | Score | Wrongly cited |
|---|---|---|
| What is the process for approving annual leave for my team? | 3.02 | [RB-005 · Database connection pool exhausted · Escalate] |
| How do I claim travel expenses after a client visit? | 3.19 | [RB-010 · Clock skew and NTP drift · Fix] |
| What laptop should I order for a new joiner? | 3.72 | [RB-008 · Failed deployment rollback · Symptoms] |
| Who approves a new vendor contract? | 3.72 | [RB-008 · Failed deployment rollback · Symptoms] |

This is the weakest result: half of the out-of-scope questions scored above the abstention threshold because generic words (approve, order, process, claim) appear in runbooks. BM25 scores are not calibrated probabilities, so a single global threshold separates in-scope from out-of-scope poorly. Note the failure mode is still bounded: the assistant only ever returns cited runbook text, so a false answer is visibly irrelevant rather than a fabricated instruction.

## What would improve this

1. **Semantic retrieval** (embeddings) alongside BM25 (hybrid search) to handle paraphrases and vague reports.
2. **Threshold calibration** on a separate development set with in/out-of-scope examples, or a small classifier for scope detection before retrieval.
3. **Clarifying questions** when the top two runbooks score closely — mirroring how an experienced support engineer triages an ambiguous report.
4. **More held-out data**: 40 questions is enough to expose failure modes, not to make tight statistical claims. Confidence intervals would be wide.
5. **Answer-quality review** by a human rater for usefulness, beyond retrieval correctness.

## Honest limitations

- Synthetic corpus of 12 runbooks; real estates have hundreds of documents with inconsistent terminology.
- Extractive answers cannot synthesise across runbooks or adapt steps to context.
- No measurement of time saved or incident outcomes — only retrieval and abstention behaviour on held-out questions.
