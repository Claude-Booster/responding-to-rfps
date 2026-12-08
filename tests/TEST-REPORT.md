# Test report

Run: `python -B tests/run_tests.py` (date 2026-11-28)

Result: 58 tests, 58 passed, 0 failed.

Coverage: golden output, CLI, worked-example checklist, positive, negative, edge (empty, binary, non-UTF-8, unicode, 5000 questions, missing path, directory, bad date), prompt-injection (directive, role hijack, exfil request, auto-submit, hidden characters, isolation from other questions), frontmatter validator, referenced files, hygiene (forbidden strings, hidden chars, static SVGs, import allowlist, no absolute paths), eval schema (6 scenarios), per-pattern directive cases, risk-flag variants, config validation, strict dates, doc consistency.

Hostile fixtures are built in memory from fragments; no temp-file writes, no baseline file.

SkillSpector 2.13.9, static and LLM stages (claude_cli provider), run alone on the release tree of this repository: analysis complete, 0 findings, risk 0 (SAFE), no baseline. This is a self-run scan, not an NVIDIA review or certification.