# MSRP 1.1 — proposed amendment; not adopted

MSRP 1.0 remains unchanged in `PROTOCOL.md`. This is an additive version of the reporting transport, not an engineering contract. Post one fenced `monolith-report` JSON object to the canonical work-order issue. Append corrections with a link to the superseded comment. No automated writeback. Department identity is a configured ID, never inferred from an account. STICKMAN IDs: lead, art, audio, sim, qa, world, gameplay, director. Existing AGENTS.md, branch/PR rules, manifests, independent QA and Lead/Director authority remain binding.

## Required fields (no extra fields)

`version` = `1.1`; `project` = owner/repo; `department` = stable mapped role ID; `work_order` = canonical ID; `issue` = issue number. The six independent dimensions are required:

| Key | Allowed values | Meaning |
|---|---|---|
| assignment | unknown, ready, submitted, working, delivered, completed, blocked | Work-order lifecycle only; completed QA can fail a candidate. Submitted is a manual record; working is a report, not telemetry. |
| validation_outcome | unknown, not_run, pass, partial, fail | Test results for declared scope; never implies integration. |
| integration | unknown, not_integrated, partial, integrated, not_applicable | Lead's runtime integration determination. |
| release_gate | unknown, hold, pass, not_applicable | Independent release recommendation for exact candidate. |
| creative_acceptance | unknown, pending, rejected, accepted, not_applicable | Only human Creative Director can grant or reject creative acceptance. |
| readiness | unknown, activate, await_delivery, await_review, await_dependency, await_decision, no_action | Next action, separate from work completion; claims require reconciliation when ambiguous. |

`candidate`: null for noncandidate tasks; otherwise object `{version,source_commit,packages:[{identity,sha256}]}`. Source is full 40 lowercase hex commit, SHA256 full 64 lowercase hex, package identities unique, 1–20 entries. Use exact shared complete package list for each candidate, even when a reviewer tests only one package. Do not publish private download paths or secrets. A candidate ID is SHA256 of UTF-8 compact JSON with recursively lexically sorted keys and packages sorted by identity (Python `json.dumps(sort_keys=True,separators=(',',':'))`, default ASCII escaping). Changing version, source or package list changes identity; re-labeling the same source and package bytes does not justify reactivation.

`dependencies`: list of `{work_order,gate,candidate_id}`. Gate is delivered, validated, integrated or accepted. `candidate_id` is null for ordinary noncandidate requirements; exact candidate hash for candidate-sensitive ones. Never use a null/wildcard candidate dependency for QA of a later build. `deliverables`, `validation`, `blockers`: string arrays, up to 50 entries each, 1–2000 chars; delivered/completed requires deliverables, blocked requires blockers, pass/partial/fail requires validation evidence. `next_action` nonempty string up to 2000 chars. `approval_required` boolean. Supply references to immutable PR commit, report paths, test scope, observed findings and limitations. Report timestamp/provenance is GitHub comment metadata.

## Reconciliation and compatibility

Both 1.0 and 1.1 parsers remain available; 1.0 reports retain their original status field and are not silently converted. 1.1 claims appear in evidence inbox; observed issue, PR, merge target, head SHA and CI conclusion are repository facts, not proof of runtime integration, QA success, live ChatGPT activity or creative acceptance. Reports with inconsistent role/project/issue are not treated as mapped reports. Source/commit references are displayed; independent hash verification and report promotion require authorized review. A newly confirmed candidate creates a distinct local QA instance linked to its candidate ID. Prior reviewed candidates cannot unlock this instance. Pilot implementation currently uses exact candidate binding for QA; general dependency object evaluation remains a future extension. No automatic activation or approval. New candidate delivery requires explicit local reconciliation of Lead evidence. Unknown/ambiguous and conflicting records remain unresolved. Manual reconciliation is not a requirement for routine observed GitHub events.

## Example — historical QA 0.6C, illustrative transport only (do not post until approved)

```monolith-report
{
  "version": "1.1",
  "project": "flyingdurian/stickman-vancouver",
  "department": "qa",
  "work_order": "QA-004",
  "issue": 33,
  "assignment": "completed",
  "validation_outcome": "fail",
  "integration": "not_applicable",
  "release_gate": "hold",
  "creative_acceptance": "not_applicable",
  "readiness": "await_delivery",
  "candidate": {
    "version": "0.6C",
    "source_commit": "9041e5175637e07454437a224a48e655cf096c94",
    "packages": [
      {
        "identity": "STICKMAN_VANCOUVER_06C_Windows.zip",
        "sha256": "70145ee3189e16f140ddbc5a5034ba191171589886fa4fb050b42aac469a5317"
      },
      {
        "identity": "STICKMAN_VANCOUVER_06C_QA_INTERNAL.zip",
        "sha256": "028f2a1fcd263fae0874d45fa524bc3acc2b0b305cc7328a876a6b86fa1579e8"
      }
    ]
  },
  "dependencies": [
    {
      "work_order": "ENGINE-008",
      "gate": "delivered",
      "candidate_id": "1c21a3564a7a11708a61e6f909f34f3fa3c75314757b0f094f3c514b8fa04a5e"
    }
  ],
  "deliverables": [
    "PR #40, report e07d60265143202ea101bceb5c6ce3b94367d2cd"
  ],
  "validation": [
    "QA004-06C-V01: exit-associated secondary vehicle damage 3/3; root cause unproven."
  ],
  "blockers": [],
  "next_action": "Await next exact candidate; do not repeat 0.6C review.",
  "approval_required": false
}
```

## Example — ART-005 offline validation and integration pending

```monolith-report
{
  "version": "1.1",
  "project": "flyingdurian/stickman-vancouver",
  "department": "art",
  "work_order": "ART-005",
  "issue": 47,
  "assignment": "delivered",
  "validation_outcome": "pass",
  "integration": "not_integrated",
  "release_gate": "not_applicable",
  "creative_acceptance": "not_applicable",
  "readiness": "await_review",
  "candidate": null,
  "dependencies": [],
  "deliverables": [
    "PR #50; d21c1befc75cc5bec7937eacf60605d7059b93c3"
  ],
  "validation": [
    "277 offline checks passed; actual Godot import and contact integration not tested."
  ],
  "blockers": [],
  "next_action": "Lead reviews and integrates authored motion.",
  "approval_required": false
}
```
