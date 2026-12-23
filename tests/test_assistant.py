import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from assistant import Assistant

a = Assistant()

def test_disk_full_cited():
    r = a.answer("filesystem is 97 percent full and writes fail with no space left")
    assert not r["abstained"] and r["citations"] and "RB-002" in r["answer"]

def test_out_of_scope_abstains():
    r = a.answer("How do I book a meeting room for Friday?")
    assert r["abstained"] and r["citations"] == []

def test_every_answer_cites_or_abstains():
    for q in ["queue backlog growing", "certificate expired", "batch job failed overnight"]:
        r = a.answer(q)
        assert r["abstained"] or len(r["citations"]) >= 1
