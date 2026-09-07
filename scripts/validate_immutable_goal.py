#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PrimaryProof(BaseModel):
    model_config = ConfigDict(extra="forbid")

    command: str = Field(min_length=1)
    expected: str = Field(min_length=1)


class ImmutableGoal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_: Literal["pi_intercom.immutable_goal.v1"] = Field(alias="schema")
    goal: str = Field(min_length=1)
    primary_proof: PrimaryProof
    completion_criteria: list[str] = Field(min_length=1)
    allowed_scope: list[str] = Field(min_length=1)
    forbidden_drift: list[str] = Field(min_length=1)
    retry_stop_rule: str = Field(min_length=1)
    proof_boundaries: list[str] = Field(min_length=1)


path = Path(__file__).resolve().parents[1] / "immutable_goal.json"
try:
    goal = ImmutableGoal.model_validate_json(path.read_text())
except Exception as exc:
    print(json.dumps({"status": "FAIL", "error": str(exc)}))
    sys.exit(1)
print(json.dumps({"status": "PASS", "schema": goal.schema_, "criteria": len(goal.completion_criteria)}))
