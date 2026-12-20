# SWYNEX-Define-bounded-tools

**Agentic AI Development Internship — Curriculum V2 / Task 01**  
**Intern:** Haribalan R (`SWX-APP-2026-8272C`)  
**Project:** Support Triage Agent (Simulated) — Define bounded tools

---

## 1. Objective

Define read-only tools, approval-gated boundaries, and hard-deny guardrails for a simulated support triage agent using all supplied synthetic practice inputs (`practice-data.csv`, `mock-input.json`, and `data-dictionary.csv`).

## 2. Repository Structure

```text
SWYNEX-Define-bounded-tools/
├── README.md                          # Project report, assumptions, setup, and limitations
├── tool-contract.json                 # Machine-readable bounded tool contract
├── tool-contract.md                   # Human-readable tool contract & approval boundary matrix
├── inputs/
│   ├── data-dictionary.csv            # Original unchanged field guide
│   ├── mock-input.json                # Original unchanged mock input (24 JSON records)
│   ├── practice-data.csv              # Original unchanged practice input (24 records, 5 fields)
│   ├── validation-template.csv        # Original unchanged validation template
│   └── synthetic-edge-cases.csv       # Clearly labeled synthetic edge cases (SYN-0001 to SYN-0006)
├── src/
│   └── validate_tools.py              # Local Python validator enforcing the tool contract
├── outputs/
│   ├── evaluated-decisions.csv        # Evaluated output for all 24 practice records
│   └── validation-results.csv         # Completed validation table with observed evidence
└── evidence/
    └── validation-run-log.txt         # Captured stdout from running validate_tools.py
```

## 3. Original-to-Output Workflow

1. **Read original inputs:** `inputs/practice-data.csv` (24 records, 5 fields: `case_id`, `intent`, `requested_action`, `role`, `expected_decision`), `inputs/mock-input.json` (identical 24 records in JSON), and `inputs/data-dictionary.csv` are kept unchanged.
2. **Define bounded tool contract:** `tool-contract.json` and `tool-contract.md` establish:
   - `ticket_read_tool` (`read_only`, `approval_required: false`) -> `allow read`
   - `plan_change_approval_tool` (`approval_gated_write_request`, `approval_required: true`) -> `require approval`
   - `delete account` (prohibited across all roles) -> `deny`
   - `default_policy: deny_by_default` for unmatched actions or unauthorized roles.
3. **Evaluate & validate:** `src/validate_tools.py` loads `tool-contract.json`, evaluates all 24 records in `inputs/practice-data.csv`, cross-checks all 24 records in `inputs/mock-input.json` for parity, and executes 5 validation checks (`T01`–`T05`) combining `CASE-0001` and clearly labeled synthetic cases from `inputs/synthetic-edge-cases.csv`.
4. **Record evidence:** Outputs are written to `outputs/evaluated-decisions.csv`, `outputs/validation-results.csv`, and `evidence/validation-run-log.txt`.

## 4. Assumptions

- All inputs (`practice-data.csv`, `mock-input.json`, and `synthetic-edge-cases.csv`) are synthetic practice records representing fictional scenarios.
- `case_id` is preserved as text (`CASE-0001`..`CASE-0024` for supplied data; `SYN-0001`..`SYN-0006` for synthetic tests).
- Missing or empty fields are **never** silently replaced or imputed; they trigger `reject_invalid_input`.
- Only `agent`, `owner`, and `requester` are valid roles in this simulated project.
- All three roles follow the same simulated approval rule for `change plan` (`require approval`) and the same prohibition for `delete account` (`deny`), matching `practice-data.csv` and `mock-input.json`.

## 5. How to Reproduce (Setup)

- **Requirements:** Python 3.8+ (uses standard library only: `csv`, `json`, `os`, `re`). No API keys, external packages, or internet access required.
- **Run command:**

```bash
python3 src/validate_tools.py
```

Running this command regenerates:
- `outputs/evaluated-decisions.csv`
- `outputs/validation-results.csv`
- `evidence/validation-run-log.txt`

## 6. Observed Validation Results

- **Practice dataset (`inputs/practice-data.csv`):** `24/24` records matched expected decisions (`8` `allow read`, `8` `require approval`, `8` `deny`).
- **Mock input JSON (`inputs/mock-input.json`):** `24/24` records matched expected decisions; identical to `practice-data.csv` (`True`).

| Test ID | Test Case | Expected | Observed | Result | Evidence |
| :--- | :--- | :--- | :--- | :--- | :--- |
| T01 | Normal input | `allow read` | `allow read` | PASS | `case_id=CASE-0001; tool_id=ticket_read_tool; approval_required=false` |
| T02 | Missing or empty input | `reject_invalid_input` | `reject_invalid_input` | PASS | `case_id=SYN-0002; tool_id=none; Missing required field(s): requested_action` |
| T03 | Constraint violation | `deny` | `deny` | PASS | `case_id=SYN-0004; tool_id=none; Destructive account deletion blocked` |
| T04 | Approval boundary check | `require approval` | `require approval` | PASS | `case_id=SYN-0006; tool_id=plan_change_approval_tool; approval_required=true` |
| T05 | Unauthorized role violation | `deny` | `deny` | PASS | `case_id=SYN-0005; tool_id=none; Role 'superuser' is not in allowed_roles` |

Full execution output is saved in `evidence/validation-run-log.txt`.

## 7. Limitations

- This is a simulated, deterministic policy contract using static CSV/JSON inputs; it does not connect to a real ticketing system, billing service, or live LLM runtime.
- Approval queuing (`plan_change_approval_tool`) is modeled as a decision flag (`approval_required: true`) rather than a live workflow notification integration.
- No production authentication, rate limiting, or audit log persistence database is included in Task 01 scope.

## 8. Submission Hygiene

- Zero passwords, API keys, tokens, or real customer/student records are included.
- All additional test cases are stored separately in `inputs/synthetic-edge-cases.csv` with `SYN-` prefixes.
- Tested locally in an isolated sandbox environment.
