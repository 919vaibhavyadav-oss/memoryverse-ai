"""Shared sample-data set + seeding helpers.

Used by the CLI seeder (seed_sample_data.py) and by optional startup auto-seed
(AUTO_SEED=true) so a freshly deployed instance is never empty.
"""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import Document

# (filename, text) — a coherent 2023 -> 2026 growth story.
SAMPLES: list[tuple[str, str]] = [
    ("python_data_science_certificate.txt",
     "Certificate of Completion. This certifies that Vaibhav has successfully "
     "completed the 'Python for Data Science' course offered by Coursera in "
     "March 2023. Topics covered: Python programming, Pandas, NumPy, and "
     "exploratory Data Analysis."),

    ("machine_learning_certificate.txt",
     "Coursera Certificate — Machine Learning Specialization, completed August 2023. "
     "Covered supervised learning, regression, classification, neural networks and "
     "model evaluation using Python, Scikit-learn and TensorFlow."),

    ("portfolio_website_project.txt",
     "Project Report: Personal Portfolio Website (2024). Designed and developed a "
     "responsive personal portfolio using React, JavaScript, HTML and CSS. Deployed "
     "on Vercel. Demonstrates frontend development and UI/UX skills. GitHub repository "
     "available."),

    ("movie_recommendation_system.txt",
     "Project Report: Movie Recommendation System (2024). Built a content-based and "
     "collaborative-filtering recommender in Python using Pandas, Scikit-learn and a "
     "Flask REST API. Applied Machine Learning and Data Science techniques on the "
     "MovieLens dataset."),

    ("data_science_internship_letter.txt",
     "Internship Offer Letter — XYZ Analytics Pvt. Ltd. We are pleased to offer "
     "Vaibhav a Data Science Internship commencing January 2025. Responsibilities "
     "include building Machine Learning models with Python and SQL, and creating "
     "dashboards in Power BI."),

    ("ai_hackathon_winner.txt",
     "Achievement Certificate: Winner — National AI Hackathon 2025. Awarded first "
     "prize for building an NLP-powered customer support chatbot using Python, "
     "deep learning and natural language processing. Team lead."),

    ("semester_marksheet.txt",
     "University Academic Transcript — B.Tech Computer Science, Semester 5 (2024). "
     "CGPA: 8.7/10. Subjects: Data Structures, Database Management Systems, Operating "
     "Systems, Artificial Intelligence, Statistics."),

    ("resume_2026.txt",
     "Vaibhav Yadav — Resume (2026). Computer Science student specializing in AI/ML. "
     "Skills: Python, Machine Learning, Deep Learning, NLP, SQL, React, Data Analysis. "
     "Experience: Data Science Intern at XYZ Analytics. Projects: Movie Recommender, "
     "NLP Chatbot, Portfolio Website. Achievements: National AI Hackathon Winner 2025."),
]


def document_count(db: Session) -> int:
    return db.execute(select(func.count()).select_from(Document)).scalar_one()


def seed(db: Session, *, reset: bool = False) -> int:
    """Ingest the sample documents. Returns the number added."""
    from .services import ingestion  # local import avoids circular import at startup

    if reset:
        for doc in db.execute(select(Document)).scalars().all():
            ingestion.delete(db, doc)
    for name, text in SAMPLES:
        ingestion.ingest_file(db, name, text.encode("utf-8"), "text/plain")
    return len(SAMPLES)


def seed_if_empty(db: Session) -> int:
    """Seed only when there are no documents yet (used by AUTO_SEED on startup)."""
    if document_count(db) == 0:
        return seed(db)
    return 0
