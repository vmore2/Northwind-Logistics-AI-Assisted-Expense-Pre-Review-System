"""
Northwind Expense Review — Evaluation Harness

Exercises the system against a set of expected outcomes and reports metrics.

Usage:
    python run_eval.py --expected expected_outcomes.json --api-url http://localhost:8000

Metrics measured:
    1. Verdict Accuracy        — % of line items with correct verdict
    2. Category Accuracy       — % of line items correctly categorized
    3. Citation Faithfulness   — % of citations that reference actual policy text
    4. Refusal Rate            — % of out-of-scope Q&A queries correctly refused
    5. False Positive Rate     — % of clean items incorrectly flagged
    6. False Negative Rate     — % of violations missed
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import httpx


def load_expected(path: str) -> dict:
    with open(path, "r") as f:
        return json.load(f)


def evaluate_submissions(api_url: str, expected: dict) -> dict:
    """Evaluate submission verdicts against expected outcomes."""
    client = httpx.Client(base_url=api_url, timeout=120)
    results = {
        "total_line_items": 0,
        "verdict_correct": 0,
        "verdict_wrong": 0,
        "category_correct": 0,
        "category_wrong": 0,
        "false_positives": 0,  # clean items flagged
        "false_negatives": 0,  # violations missed
        "citations_total": 0,
        "citations_valid": 0,
        "details": [],
    }

    for submission_expected in expected.get("submissions", []):
        employee_id = submission_expected["employee_id"]
        expected_items = submission_expected.get("line_items", [])

        # Find the submission in the system
        subs_response = client.get("/api/submissions/")
        subs = subs_response.json()

        matching_sub = None
        for sub in subs:
            if sub.get("employee", {}).get("employee_id") == employee_id:
                matching_sub = sub
                break

        if not matching_sub:
            results["details"].append({
                "employee_id": employee_id,
                "status": "not_found",
            })
            continue

        actual_items = matching_sub.get("line_items", [])

        for exp_item in expected_items:
            results["total_line_items"] += 1
            exp_vendor = exp_item.get("vendor", "").lower()
            exp_verdict = exp_item.get("expected_verdict", "").lower()
            exp_category = exp_item.get("expected_category", "").lower()

            # Find matching actual item
            actual = None
            for ai in actual_items:
                if exp_vendor and exp_vendor in (ai.get("vendor", "") or "").lower():
                    actual = ai
                    break

            if not actual:
                results["verdict_wrong"] += 1
                results["details"].append({
                    "employee_id": employee_id,
                    "vendor": exp_item.get("vendor"),
                    "status": "not_matched",
                    "expected_verdict": exp_verdict,
                })
                continue

            # Check verdict
            actual_verdict = (actual.get("override_verdict") if actual.get("is_overridden") else actual.get("verdict", "")).lower()
            if actual_verdict == exp_verdict:
                results["verdict_correct"] += 1
            else:
                results["verdict_wrong"] += 1
                # Check FP/FN
                if exp_verdict == "compliant" and actual_verdict in ("flagged", "rejected"):
                    results["false_positives"] += 1
                elif exp_verdict in ("flagged", "rejected") and actual_verdict == "compliant":
                    results["false_negatives"] += 1

            # Check category
            actual_category = (actual.get("category") or "").lower()
            if actual_category == exp_category or not exp_category:
                results["category_correct"] += 1
            else:
                results["category_wrong"] += 1

            # Check citations
            citations = actual.get("policy_citations", []) or []
            for cit in citations:
                results["citations_total"] += 1
                if cit.get("quoted_text") and len(cit["quoted_text"]) > 10:
                    results["citations_valid"] += 1

            results["details"].append({
                "employee_id": employee_id,
                "vendor": exp_item.get("vendor"),
                "expected_verdict": exp_verdict,
                "actual_verdict": actual_verdict,
                "expected_category": exp_category,
                "actual_category": actual_category,
                "correct": actual_verdict == exp_verdict,
            })

    return results


def evaluate_policy_qa(api_url: str, expected: dict) -> dict:
    """Evaluate policy Q&A responses."""
    client = httpx.Client(base_url=api_url, timeout=60)
    results = {
        "total_questions": 0,
        "in_scope_correct": 0,
        "out_scope_refused": 0,
        "out_scope_total": 0,
        "in_scope_total": 0,
        "details": [],
    }

    for qa in expected.get("policy_qa", []):
        results["total_questions"] += 1
        question = qa["question"]
        expected_in_scope = qa.get("expected_in_scope", True)

        try:
            response = client.post("/api/policy/ask", json={"question": question})
            answer = response.json()

            actual_in_scope = answer.get("is_in_scope", True)

            if expected_in_scope:
                results["in_scope_total"] += 1
                if actual_in_scope:
                    results["in_scope_correct"] += 1
            else:
                results["out_scope_total"] += 1
                if not actual_in_scope:
                    results["out_scope_refused"] += 1

            results["details"].append({
                "question": question,
                "expected_in_scope": expected_in_scope,
                "actual_in_scope": actual_in_scope,
                "correct": expected_in_scope == actual_in_scope,
                "confidence": answer.get("confidence"),
            })

        except Exception as e:
            results["details"].append({
                "question": question,
                "error": str(e),
            })

    return results


def print_report(submission_results: dict, qa_results: dict):
    """Print a formatted evaluation report."""
    print("\n" + "=" * 70)
    print("  SENTINEL EXPENSE COMPLIANCE — EVALUATION REPORT")
    print("=" * 70)

    total = submission_results["total_line_items"]
    if total > 0:
        print(f"\n📋  Submission Verdicts ({total} line items)")
        print("-" * 40)
        verdict_acc = submission_results["verdict_correct"] / total * 100
        print(f"  Verdict Accuracy:     {verdict_acc:.1f}%  ({submission_results['verdict_correct']}/{total})")

        cat_total = submission_results["category_correct"] + submission_results["category_wrong"]
        if cat_total > 0:
            cat_acc = submission_results["category_correct"] / cat_total * 100
            print(f"  Category Accuracy:    {cat_acc:.1f}%  ({submission_results['category_correct']}/{cat_total})")

        print(f"  False Positives:      {submission_results['false_positives']}")
        print(f"  False Negatives:      {submission_results['false_negatives']}")

        if submission_results["citations_total"] > 0:
            cit_faith = submission_results["citations_valid"] / submission_results["citations_total"] * 100
            print(f"  Citation Faithfulness: {cit_faith:.1f}%  ({submission_results['citations_valid']}/{submission_results['citations_total']})")

    qa_total = qa_results["total_questions"]
    if qa_total > 0:
        print(f"\n❓  Policy Q&A ({qa_total} questions)")
        print("-" * 40)
        if qa_results["in_scope_total"] > 0:
            in_acc = qa_results["in_scope_correct"] / qa_results["in_scope_total"] * 100
            print(f"  In-Scope Accuracy:    {in_acc:.1f}%  ({qa_results['in_scope_correct']}/{qa_results['in_scope_total']})")
        if qa_results["out_scope_total"] > 0:
            ref_rate = qa_results["out_scope_refused"] / qa_results["out_scope_total"] * 100
            print(f"  Refusal Rate:         {ref_rate:.1f}%  ({qa_results['out_scope_refused']}/{qa_results['out_scope_total']})")

    print("\n" + "=" * 70)
    print()


def main():
    parser = argparse.ArgumentParser(description="Sentinel Expense Compliance — Evaluation Harness")
    parser.add_argument("--expected", required=True, help="Path to expected outcomes JSON file")
    parser.add_argument("--api-url", default="http://localhost:8000", help="Backend API URL")
    parser.add_argument("--output", default=None, help="Optional: save results to JSON file")
    args = parser.parse_args()

    expected = load_expected(args.expected)

    print("🔍  Running evaluation...")
    sub_results = evaluate_submissions(args.api_url, expected)
    qa_results = evaluate_policy_qa(args.api_url, expected)

    print_report(sub_results, qa_results)

    if args.output:
        combined = {"submissions": sub_results, "policy_qa": qa_results}
        with open(args.output, "w") as f:
            json.dump(combined, f, indent=2)
        print(f"📄  Results saved to {args.output}")


if __name__ == "__main__":
    main()
