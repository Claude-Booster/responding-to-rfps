# Output template

```
# Draft response: <RFP name>   (DRAFT - not submitted)

## Answers
### Q<id>  [status] [confidence]
<answer text>
Source: [<entry id> | <source field>]

## Gap register
| Q | Status | Reason | Owner to contact | Evidence needed |

## Run log
- Questions: N; MATCH a; PARTIAL b; SME_REVIEW c; GAP d; QUARANTINED e
- Injection leads raised: f; leads cleared by the model: g; confirmed and quarantined: e (plus any found by the model's own screening)
- Tools used: Read, Grep, Write; triage by Grep, or by user-run helper output (state which)
- Self-check: citations present, no stale entry used as final, no fabricated facts
- Human gate: draft only; SME and sales-lead approval required before release
```
