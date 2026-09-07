#!/usr/bin/env python3
"""Retained eval: Pydantic JSON packets + bidirectional pi-intercom exchange."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator


class Triage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1)
    layer: str = Field(min_length=1)
    cause: str = Field(min_length=1)


class CollabQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_: Literal["lazy_report_shame.collab_question.v1"] = Field(alias="schema")
    question_id: str = Field(min_length=1)
    triage: Triage
    question: str = Field(min_length=1)
    required_response_schema: Literal["lazy_report_shame.collab_answer.v1"]
    allowed_answers: list[str] = Field(min_length=1)


class CollabAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_: Literal["lazy_report_shame.collab_answer.v1"] = Field(alias="schema")
    question_id: str = Field(min_length=1)
    answer: str = Field(min_length=1)
    allowed_answers: list[str] = Field(min_length=1)
    triage: Triage
    proof_boundary: str = Field(min_length=1)

    @model_validator(mode="after")
    def answer_must_be_allowed(self) -> "CollabAnswer":
        if self.answer not in self.allowed_answers:
            raise ValueError("collab_answer_not_allowed")
        return self


def validate_exchange(question_raw: dict, answer_raw: dict) -> None:
    question = CollabQuestion.model_validate(question_raw)
    answer = CollabAnswer.model_validate(answer_raw)
    if answer.question_id != question.question_id:
        raise ValueError("collab_question_id_mismatch")
    if answer.allowed_answers != question.allowed_answers:
        raise ValueError("collab_allowed_answers_mismatch")
    if answer.schema_ != question.required_response_schema:
        raise ValueError("collab_response_schema_mismatch")


def run_bidirectional_extension_test(repo: Path) -> dict:
    cmd = ["npx", "tsx", "scripts/bidirectional_client_probe.ts"]
    proc = subprocess.run(cmd, cwd=repo, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    return {
        "command": " ".join(cmd),
        "exit_code": proc.returncode,
        "stdout_tail": proc.stdout[-2000:],
        "stderr_tail": proc.stderr[-2000:],
    }


def skill_composes_ops_herdr(repo: Path) -> bool:
    text = (repo / "skills" / "pi-intercom" / "SKILL.md").read_text()
    return "composes:\n  - ops-herdr" in text and "Herdr bridge is the owner" in text


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    repo = Path(__file__).resolve().parents[1]
    triage = {
        "code": "shame_unclassified_3735e91b",
        "layer": "pi-intercom",
        "cause": "Retained eval for Pydantic-validated JSON packets and bidirectional extension communication.",
    }
    question = {
        "schema": "lazy_report_shame.collab_question.v1",
        "question_id": "pi-intercom-eval-bidirectional-json",
        "triage": triage,
        "question": "Does the pi-intercom exchange satisfy the communication contract?",
        "required_response_schema": "lazy_report_shame.collab_answer.v1",
        "allowed_answers": ["SUFFICIENT", "NEEDS_FIX"],
    }
    answer = {
        "schema": "lazy_report_shame.collab_answer.v1",
        "question_id": "pi-intercom-eval-bidirectional-json",
        "answer": "SUFFICIENT",
        "allowed_answers": ["SUFFICIENT", "NEEDS_FIX"],
        "triage": triage,
        "proof_boundary": "Pydantic validates packet shape and cross-packet binding; the Node integration test proves broker-mediated ask/reply and structured JSON reply parsing in-process.",
    }

    checks: dict[str, object] = {}
    ok = True
    try:
        validate_exchange(question, answer)
        checks["valid_exchange"] = True
    except (ValidationError, ValueError) as exc:
        ok = False
        checks["valid_exchange"] = False
        checks["valid_exchange_error"] = str(exc)

    bad_answer = {**answer, "question_id": "wrong-question"}
    try:
        validate_exchange(question, bad_answer)
        ok = False
        checks["mismatch_rejected"] = False
    except ValueError as exc:
        checks["mismatch_rejected"] = "collab_question_id_mismatch" in str(exc)
        ok = ok and bool(checks["mismatch_rejected"])
    except ValidationError as exc:
        ok = False
        checks["mismatch_rejected"] = False
        checks["mismatch_error"] = str(exc)

    node = run_bidirectional_extension_test(repo)
    checks["bidirectional_extension_test"] = node
    ok = ok and node["exit_code"] == 0

    checks["skill_composes_ops_herdr"] = skill_composes_ops_herdr(repo)
    ok = ok and checks["skill_composes_ops_herdr"] is True

    report = {
        "schema": "pi_intercom.agentic_eval.pydantic_bidirectional.v1",
        "status": "PASS" if ok else "FAIL",
        "pydantic_validated": checks.get("valid_exchange") is True,
        "adversarial_mismatch_rejected": checks.get("mismatch_rejected") is True,
        "bidirectional_communication_verified": node["exit_code"] == 0,
        "ops_herdr_composed": checks["skill_composes_ops_herdr"] is True,
        "checks": checks,
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
