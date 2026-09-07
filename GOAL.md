# Immutable Goal: pi-intercom Fork

Make pi-intercom a reliable local collaboration bridge for Pi sessions and
Herdr-managed terminal agents without prose-only closure or hidden unvalidated
state.

## Primary proof

```bash
cd /home/graham/workspace/experiments/agent-skills && \
  skills/agentic-evals/run.sh run \
  /home/graham/.pi/agent/git/github.com/nicobailon/pi-intercom/fixtures/agentic_eval.json \
  --output /tmp/pi-intercom-agentic-eval.json
```

Expected read-back: `readiness READY`; every required case `PASS`; the report
shows Pydantic validation, adversarial mismatch rejection, bidirectional
ask/reply, and `ops_herdr_composed: true`.

## Completion criteria

- Collaboration question and answer packets validate with an executable typed
  schema before acceptance.
- A mismatched answer `question_id` is rejected by the retained eval.
- A broker-mediated ask/reply path delivers the question, returns the answer,
  and preserves `replyTo` binding.
- The pi-intercom skill composes `ops-herdr` and tells agents to use the Herdr
  bridge for Herdr-only terminal sessions.
- The retained `$agentic-evals` fixture passes with at least two trials and a
  read-back report.

## Allowed scope

- `skills/pi-intercom/SKILL.md`
- `fixtures/agentic_eval.json`
- small validation/probe scripts used by the retained eval
- package metadata only if required to ship those files

## Forbidden drift

- Do not redesign broker routing or session identity unless the primary proof
  fails because of that code.
- Do not add dashboards, new transports, new Herdr implementations, or broad
  project-watchdog behavior.
- Do not treat a delivered message, green unit test, or peer prose alone as
  closure proof.
- Do not claim cross-machine delivery, universal send-path enforcement, or
  production Herdr availability unless separately proven.

## Retry/stop rule

If the same primary proof failure survives two focused attempts, stop and report
the failed command, output, changed files, artifact paths, hypothesis, and one
concrete next action.

## Proof boundaries

- The primary proof is local and broker-mediated; it does not prove cross-machine
  networking.
- Pydantic validates packet shape and exchange binding when invoked; it does not
  force every human peer to run the validator before sending.
- `ops-herdr` composition proves the skill loads the right context; Herdr runtime
  behavior remains owned by `ops-herdr` bridge evals.
