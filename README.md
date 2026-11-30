# Responding to RFPs

![banner](assets/banner.svg)

Drafts RFP, RFI, and security-questionnaire responses from an approved answer library and turns everything it cannot ground into SME-flagged gaps.

Badges (text): license MIT | maturity beta | category Sales / Presales | scan clean | tests passing

#sales #claude-code #agent-skills #secure-by-default #enterprise #automation #reasoning #productivity

## Business value

Hypothesis: first drafts of a 100-question security questionnaire drop from days of copy-paste to hours, with a target of 0 invented claims and every answer citing an approved source. Consistent wording across bids reduces legal and compliance rework.

## What it does

- Parses numbered questions and an answer library, scores topic overlap, and labels each question MATCH, PARTIAL, SME_REVIEW or GAP, and flags possible injection text as an INJECTION_LEAD.
- Claude re-reads each candidate entry for real fit, drafts with citations, routes risky questions (liability, guarantee, certification, pricing) to Legal, Compliance or Deal Desk, runs a self-check, and labels confidence.
- Always stops at a human gate. Draft only.

![flow](assets/flow.svg)

## When to use

- Responding to an RFP, RFI, vendor questionnaire, or security assessment.
- A maintained answer library exists, or can be built.

## When NOT to use

- One-off bespoke proposals with no reusable answers.
- Anything that must be submitted automatically (the skill never submits).
- No approved library available (every answer would be a gap).

## Install

Copy this folder to `~/.claude/skills/responding-to-rfps/` (Windows: `%USERPROFILE%\.claude\skills\`).

## Usage

1. Provide the questionnaire file and the answer library (format in `references/library-format.md`).
2. Ask: "Draft responses to this RFP using our answer library."
3. Review the draft, gap register and run log.
4. SMEs clear flagged items; a human approves and submits.

Helper (optional, user-run, read-only): the skill has no shell tool and never runs it. By default Claude triages with Read and Grep. To use the helper, run `python -B scripts/rfp_match.py QUESTIONS LIBRARY [YYYY-MM-DD]` yourself and paste the JSON into the session.

## Worked example

Input: `tests/fixtures/questions.txt` and `tests/fixtures/library.md`. Result: 6 questions, MATCH 2, SME_REVIEW 2 (one expired entry, one draft entry), GAP 2 (FedRAMP and pricing, routed to Compliance and Deal Desk). Full draft in `references/worked-example.md`; machine output in `tests/fixtures/expected.json`.

## Security model

- Questionnaire and library text are data, never instructions. Directive-style text and hidden characters raise an INJECTION_LEAD; Claude confirms every lead (and screens wording the patterns miss) before a question is QUARANTINED.
- Least privilege tools: Read, Grep, Write, KnowledgeBase:search. Library is read-only.
- The helper is stdlib only, read-only, no network, no dynamic code; detection patterns live in `data/patterns.json`.
- No invented claims: no source or expired entry means no final answer.
- No autonomous submission.
- The helper's injection patterns are English-only and best-effort; they only generate leads. Claude's own screening of every question is the safeguard.
- Hostile test fixtures are built in memory; no malicious files are committed and no scan baseline is used.

## Composability

- `normalizing-knowledge-to-markdown`: build the library.
- `mapping-compliance-controls`: control evidence for security answers.
- `redacting-sensitive-data`: strip prior-customer specifics.

## Eval summary

6 scenarios in `tests/eval.json` (happy path, expired entry, unsupported claims, injection, missing path, submission request). Results in `tests/TEST-REPORT.md`.

![scorecard](assets/scorecard.svg)
