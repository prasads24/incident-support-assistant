"""Extractive incident-support assistant over synthetic runbooks.

Retrieval: BM25 over runbook sections (chunks). Answers are assembled only
from retrieved passages, each with a citation. Weak matches abstain.
No external APIs or keys required.
"""
import json, math, os, re
from collections import Counter

STOP = set("the a an and or of to in on for is are was were be been it its this that with as at by from what how why when do does did i we you our my me should can could would if then than so such into over under after before during".split())
DATA = os.path.join(os.path.dirname(__file__), "..", "data", "runbooks.json")
# Calibrated on development phrasings only; held-out set was not used for tuning.
ABSTAIN_THRESHOLD = 2.2

def tokens(text):
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOP and len(t) > 2]

def load_chunks(path=DATA):
    chunks = []
    for rb in json.load(open(path)):
        for section, text in rb["sections"].items():
            chunks.append({"runbook_id": rb["id"], "title": rb["title"],
                           "section": section, "text": text,
                           "citation": f'[{rb["id"]} · {rb["title"]} · {section}]'})
    return chunks

class Assistant:
    def __init__(self, chunks=None):
        self.chunks = chunks or load_chunks()
        self.doc_tokens = [tokens(c["title"] + " " + c["section"] + " " + c["text"]) for c in self.chunks]
        self.avg_len = sum(len(d) for d in self.doc_tokens) / len(self.doc_tokens)
        df = Counter()
        for d in self.doc_tokens:
            df.update(set(d))
        n = len(self.chunks)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def search(self, query, k=5):
        q = tokens(query)
        scored = []
        for chunk, doc in zip(self.chunks, self.doc_tokens):
            tf = Counter(doc); score = 0.0
            for term in q:
                if term not in tf: continue
                denom = tf[term] + 1.5 * (0.25 + 0.75 * len(doc) / self.avg_len)
                score += self.idf.get(term, 0) * (tf[term] * 2.5) / denom
            scored.append((score, chunk))
        scored.sort(key=lambda x: -x[0])
        return scored[:k]

    def answer(self, query):
        results = self.search(query, k=6)
        top_score, top = results[0]
        if top_score < ABSTAIN_THRESHOLD:
            return {"abstained": True, "confidence": "low", "score": round(top_score, 2),
                    "answer": "I don't have a good match for that in the runbook corpus, so I won't guess. "
                              "Try describing the symptom, error message, or affected component, or escalate to the on-call engineer.",
                    "citations": [], "sources": []}
        # Prefer Checks + Fix sections from the best-matching runbook, plus the top chunk overall.
        best_id = top["runbook_id"]
        chosen, seen = [], set()
        for score, chunk in results:
            key = (chunk["runbook_id"], chunk["section"])
            if chunk["runbook_id"] == best_id and chunk["section"] in ("Checks", "Fix", "Escalate") and key not in seen:
                chosen.append((score, chunk)); seen.add(key)
        if not chosen:
            chosen = [results[0]]
        chosen.sort(key=lambda x: ("Checks", "Fix", "Escalate", "Symptoms").index(x[1]["section"]))
        lines = [f"Most relevant runbook: {best_id} — {top['title']} (match score {top_score:.2f})."]
        for _, c in chosen:
            lines.append(f"{c['section']}: {c['text']} {c['citation']}")
        confidence = "high" if top_score >= 5 else "medium"
        if confidence == "medium":
            lines.append("Note: this is a moderate match — verify the symptoms fit before acting.")
        return {"abstained": False, "confidence": confidence, "score": round(top_score, 2),
                "answer": "\n".join(lines),
                "citations": [c["citation"] for _, c in chosen],
                "sources": [{"runbook_id": c["runbook_id"], "section": c["section"],
                             "score": round(s, 2)} for s, c in chosen]}

if __name__ == "__main__":
    import sys
    q = " ".join(sys.argv[1:]) or "disk full on application server"
    print(Assistant().answer(q)["answer"])
