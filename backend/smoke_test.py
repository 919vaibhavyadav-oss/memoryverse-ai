"""End-to-end smoke test of the MemoryVerse AI backend (heuristic mode)."""
import os
import sys

# Use an isolated temp data dir so we don't pollute the real one.
os.environ["DATA_DIR"] = "data_smoketest"

sys.path.insert(0, os.path.abspath("."))

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402

client = TestClient(app)

SAMPLES = [
    ("python_cert.txt",
     "Certificate of Completion. This certifies that the learner has completed "
     "the Python for Data Science course on Coursera in 2023, covering Python, "
     "Pandas, NumPy and Data Analysis."),
    ("ml_project.txt",
     "Project Report: Movie Recommendation System built in 2024. Implemented using "
     "Python, Scikit-learn and Machine Learning collaborative filtering. Deployed a "
     "Flask API. GitHub repository included."),
    ("internship_letter.txt",
     "Internship Offer Letter. XYZ Analytics is pleased to offer you a Data Science "
     "internship starting 2025. You will work with Python, SQL and Machine Learning."),
    ("hackathon_award.txt",
     "Achievement: Winner of the National AI Hackathon 2025 for building an NLP "
     "chatbot. Awarded first prize."),
]

print("== health ==")
r = client.get("/api/health")
print(r.status_code, r.json())

print("\n== ingest ==")
for name, body in SAMPLES:
    r = client.post("/api/ingest/file", files={"file": (name, body.encode(), "text/plain")})
    d = r.json()
    print(f"  {name:24s} -> [{d['category']:14s}] '{d['title']}' skills={d['skills']} date={d['event_date']}")

print("\n== stats ==")
print(client.get("/api/stats").json())

print("\n== search: 'show my certificates' ==")
r = client.post("/api/search", json={"query": "show my certificates"}).json()
print("answer:", r["answer"][:200])
print("detected_category:", r["detected_category"])
for item in r["results"]:
    print(f"  {item['score']:.3f} [{item['document']['category']}] {item['document']['title']}")

print("\n== search: 'AI projects' ==")
r = client.post("/api/search", json={"query": "AI and machine learning projects"}).json()
for item in r["results"]:
    print(f"  {item['score']:.3f} [{item['document']['category']}] {item['document']['title']}")

print("\n== graph ==")
g = client.get("/api/graph").json()
print(f"  nodes={len(g['nodes'])} edges={len(g['edges'])}")
print("  insights:", g["insights"][:3])
print("  careers:", g["career_paths"])

print("\n== timeline ==")
t = client.get("/api/timeline").json()
for e in t["events"]:
    print(f"  {e['year']}  [{e['category']}]  {e['title']}")

print("\nOK: smoke test passed.")
