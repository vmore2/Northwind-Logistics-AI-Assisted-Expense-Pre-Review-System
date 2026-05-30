# Evaluation Harness

## Overview

This evaluation harness tests the Northwind Expense Review system against a set of expected outcomes. It measures accuracy, faithfulness, and refusal capability.

## Usage

```bash
# Ensure the backend is running at http://localhost:8000
python run_eval.py --expected expected_outcomes.json --api-url http://localhost:8000

# Save results to a file
python run_eval.py --expected expected_outcomes.json --output results.json
```

## Expected Outcomes Format

```json
{
  "submissions": [
    {
      "employee_id": "NW-04821",
      "line_items": [
        {
          "vendor": "United Airlines",
          "expected_verdict": "compliant",
          "expected_category": "flight"
        }
      ]
    }
  ],
  "policy_qa": [
    {
      "question": "What is the dinner cap?",
      "expected_in_scope": true
    }
  ]
}
```

## Metrics

1. **Verdict Accuracy** — % of correct verdicts
2. **Category Accuracy** — % of correct expense categorizations
3. **Citation Faithfulness** — % of citations with substantial quoted text
4. **False Positive Rate** — clean items incorrectly flagged
5. **False Negative Rate** — violations missed
6. **Refusal Rate** — out-of-scope questions correctly declined

## Adding Test Cases

Edit `expected_outcomes.json` to add new test cases. The harness matches items by vendor name substring.
