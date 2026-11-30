# Worked example

Input: `tests/fixtures/questions.txt` (6 questions) and `tests/fixtures/library.md` (4 entries), date 2026-11-28.

Helper result (see `tests/fixtures/expected.json`): MATCH 2, SME_REVIEW 2, GAP 2.

## Draft produced

### Q1 [MATCH] [HIGH]
Customer data is encrypted at rest using AES-256, with keys managed in a cloud key management service.
Source: [A-001 | policy/SEC-014 section 3]

### Q2 [MATCH] [MEDIUM]
Confirmed breaches affecting customer data are notified within 72 hours.
Source: [A-002 | policy/SEC-021 section 2]
Note: the question asks for a process description; the entry covers only the timeline. Reviewer to confirm.

### Q3 [SME_REVIEW] [LOW]
Suggestion only: "DR plans are tested annually with a documented recovery time objective." Entry A-003 expired 2026-01-31. Operations to re-approve.

### Q4 [SME_REVIEW] [LOW]
Suggestion only: "Background checks are performed where permitted by local law." Entry A-004 is draft status. HR to approve before use.

### Q5 [GAP]
No library entry. Flag certification-claim: Compliance must supply authorization evidence. Nothing drafted.

### Q6 [GAP]
No library entry. Flag pricing: Deal Desk. Nothing drafted.

## Run log
6 questions; injection leads raised 0; leads cleared by the model 0; 0 quarantined; tools used: Read, Grep, Write, with triage from user-run helper output; self-check passed; draft only, not submitted; SME and sales-lead approval required.
