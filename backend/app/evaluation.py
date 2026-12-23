"""Synthetic 20-question retrieval evaluation for the hackathon demo."""

import json

from .rag import policy_retriever


EVALUATION_QUESTIONS = [
    ("What attendance percentage is required?", "attendance_policy.md"),
    ("How is attendance calculated?", "attendance_policy.md"),
    ("What should I do if an absence is recorded incorrectly?", "attendance_policy.md"),
    ("Who should I contact if my attendance is below the minimum?", "attendance_policy.md"),
    ("Can the assistant approve an attendance exception?", "attendance_policy.md"),
    ("How do I submit a leave request?", "leave_policy.md"),
    ("Does submitting a leave request mean it is approved?", "leave_policy.md"),
    ("What documents might be needed for medical leave?", "leave_policy.md"),
    ("Who reviews a leave request?", "leave_policy.md"),
    ("What should I do for an urgent absence?", "leave_policy.md"),
    ("What factors can be considered for a scholarship?", "scholarship_policy.md"),
    ("Where do I submit a scholarship application?", "scholarship_policy.md"),
    ("How do I confirm a scholarship deadline?", "scholarship_policy.md"),
    ("What may be required to renew an award?", "scholarship_policy.md"),
    ("Does the assistant decide who receives financial aid?", "scholarship_policy.md"),
    ("What identification should I bring to an exam?", "examination_policy.md"),
    ("How do I ask for a makeup exam after missing one?", "examination_policy.md"),
    ("Are makeup exams approved automatically?", "examination_policy.md"),
    ("Who should I contact about exam accommodations?", "examination_policy.md"),
    ("Where are exam timetable changes announced?", "examination_policy.md"),
]


def run_retrieval_evaluation(retriever=policy_retriever, top_k: int = 2) -> dict:
    """Report expected-source top-1 accuracy and source recall@k."""
    top_k = max(1, top_k)
    results = []
    top1_hits = 0
    top_k_hits = 0

    for question, expected_source in EVALUATION_QUESTIONS:
        citations = retriever.search(question, top_k=top_k)
        sources = [citation["source"] for citation in citations]
        top1_match = bool(sources and sources[0] == expected_source)
        top_k_match = expected_source in sources
        top1_hits += int(top1_match)
        top_k_hits += int(top_k_match)
        results.append(
            {
                "question": question,
                "expected_source": expected_source,
                "retrieved_sources": sources,
                "top1_match": top1_match,
                "top_k_match": top_k_match,
            }
        )

    total = len(results)
    return {
        "total_questions": total,
        "top_k": top_k,
        "top1_hits": top1_hits,
        "top1_accuracy": round(top1_hits / total, 3),
        "top_k_hits": top_k_hits,
        "recall_at_k": round(top_k_hits / total, 3),
        "results": results,
    }


if __name__ == "__main__":
    print(json.dumps(run_retrieval_evaluation(), indent=2))
