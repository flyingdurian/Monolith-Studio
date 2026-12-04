# Monolith reporting protocol 1.0 — PROPOSED, not adopted

Transport: one top-level GitHub issue comment containing exactly one fenced `monolith-report` JSON object. The comment must be on the named issue, in the named project. Append a new comment for every material change; corrections must reference the old comment in prose. Do not edit/delete history except to remove secrets. GitHub account identity is not department identity: role ID is explicit and checked against the local work-order mapping. A valid report is a claim, not proof; evidence is linked and reviewed by the responsible human/lead. Unstructured legacy comments remain visible as repository evidence. No automated comment posting. Adoption requires Lead review and Director authorization.

Required keys (no extras): version (literal `1.0`), project (`owner/repo`), department (configured stable role ID), work_order (stable assignment ID), issue (integer), status (working, delivered, validated, integrated, blocked, approval, accepted), dependencies (array of work-order IDs optionally `@delivered`, `@validated`, `@integrated`, `@approval`, `@accepted`), deliverables (array of PR/commit/path/hash references), validation (array of exact test evidence and limitations), blockers (array of reasons), next_action (nonempty string), approval_required (boolean). Arrays can be empty except blockers for blocked, deliverables for delivered, validation for validated. Keep each string <=2000 characters, arrays <=50. Never include credentials/private chat URLs. Report time and provenance come from GitHub comment metadata. Reported working does not mean ChatGPT is currently executing. Submitted is a local Director action, not a report status. Accepted is reserved for human creative authority; a report claiming acceptance is never automatically promoted.

## Example — illustrative, not a real ART-005 delivery

```monolith-report
{"version":"1.0","project":"flyingdurian/stickman-vancouver","department":"art","work_order":"ART-005","issue":47,"status":"working","dependencies":[],"deliverables":[],"validation":[],"blockers":[],"next_action":"Author motion clips against the exact rig; report validation and PR when available.","approval_required":false}
```

## Example — illustrative blocked QA report

```monolith-report
{"version":"1.0","project":"flyingdurian/stickman-vancouver","department":"qa","work_order":"QA-004","issue":33,"status":"blocked","dependencies":["ENGINE-008@delivered"],"deliverables":[],"validation":["0.6B independent report exists; new exact candidate not validated."],"blockers":["Await exact 0.6C candidate and hash."],"next_action":"Lead publishes candidate identity and test instructions; QA verifies independently.","approval_required":true}
```

## Reconciliation and authority

Local workflow: unknown -> ready -> submitted -> working (optional) -> delivered -> validated -> integrated -> approval -> accepted; blocked is reversible through explicit reconciliation. Each transition requires a reason/evidence note. Dependency thresholds are explicit, default integrated. A closed issue, merged PR, successful CI or reported status alone cannot advance the local lifecycle. A merged PR proves merge to its base only. New issues are imported into unknown state with manually mapped department. Director acceptance is never inferred. Reports currently appear in the evidence inbox; Director reconciles them manually. Automated cross-checking of PR/commit references, validated report promotion, signed identities, edits/deletions ledger and formal JSON Schema are future work.
