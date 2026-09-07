#!/usr/bin/env python3
"""Adversarial packet checks for pi-intercom collaboration JSON."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eval_pydantic_bidirectional import validate_exchange  # noqa: E402


TRIAGE = {
    "code": "shame_unclassified_3735e91b",
    "layer": "pi-intercom",
    "cause": "adversarial packet validation eval",
}
QUESTION = {
    "schema": "lazy_report_shame.collab_question.v1",
    "question_id": "pi-intercom-adversarial-json",
    "triage": TRIAGE,
    "question": "Is this sufficient?",
    "required_response_schema": "lazy_report_shame.collab_answer.v1",
    "allowed_answers": ["SUFFICIENT", "NEEDS_FIX"],
}
ANSWER = {
    "schema": "lazy_report_shame.collab_answer.v1",
    "question_id": "pi-intercom-adversarial-json",
    "answer": "SUFFICIENT",
    "allowed_answers": ["SUFFICIENT", "NEEDS_FIX"],
    "triage": TRIAGE,
    "proof_boundary": "adversarial validation only",
}


def expect_reject(name: str, question: object, answer: object, expected: str) -> dict:
    try:
        if not isinstance(question, dict) or not isinstance(answer, dict):
            raise TypeError("collab_packets_must_be_json_objects")
        validate_exchange(question, answer)
    except (ValidationError, ValueError, TypeError) as exc:
        text = str(exc)
        return {"name": name, "status": "PASS", "expected": expected, "error": text}
    return {"name": name, "status": "FAIL", "expected": expected, "error": "accepted_invalid_packet"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    cases = [
        expect_reject("prose-question-rejected", "please approve", ANSWER, "collab_packets_must_be_json_objects"),
        expect_reject("answer-extra-field-rejected", QUESTION, {**ANSWER, "verified": True}, "extra_forbidden"),
        expect_reject("answer-not-allowed-rejected", QUESTION, {**ANSWER, "answer": "MAYBE"}, "collab_answer_not_allowed"),
        expect_reject("question-id-mismatch-rejected", QUESTION, {**ANSWER, "question_id": "wrong"}, "collab_question_id_mismatch"),
        expect_reject("allowed-answers-mismatch-rejected", QUESTION, {**ANSWER, "allowed_answers": ["SUFFICIENT", "NEEDS_FIX", "MAYBE"]}, "collab_allowed_answers_mismatch"),
        expect_reject("response-schema-mismatch-rejected", {**QUESTION, "required_response_schema": "lazy_report_shame.collab_answer.v1x"}, ANSWER, "literal_error"),
    ]
    ok = all(case["status"] == "PASS" and case["expected"] in case["error"] for case in cases)
    report = {
        "schema": "pi_intercom.agentic_eval.adversarial_packets.v1",
        "status": "PASS" if ok else "FAIL",
        "rejected": sum(1 for case in cases if case["status"] == "PASS" and case["expected"] in case["error"]),
        "case_count": len(cases),
        "cases": cases,
    }
    Path(args.output).write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
