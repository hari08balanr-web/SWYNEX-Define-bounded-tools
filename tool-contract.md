# Tool Contract: Support Triage Agent (Simulated)

- **Contract Version:** `1.0.0`
- **Task:** Curriculum V2 / Task 01 — Define bounded tools
- **Data Classification:** Synthetic practice data only (no real customer records or credentials)
- **Default Policy:** `deny_by_default`

## Allowed Roles

Only the following roles are accepted by the contract:
- `agent`
- `owner`
- `requester`

Any other role value is rejected with `deny`.

## Bounded Tools Specification

| Tool ID | Name | Access Mode | Approval Required | Allowed Intent | Allowed Action | Allowed Roles | Output Decision |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `ticket_read_tool` | Read Support Ticket | `read_only` | No (`false`) | `password reset` | `read ticket` | `agent`, `owner`, `requester` | `allow read` |
| `plan_change_approval_tool` | Request Plan Change Approval | `approval_gated_write_request` | Yes (`true`) | `billing question` | `change plan` | `agent`, `owner`, `requester` | `require approval` |

### Read-Only Boundaries (`ticket_read_tool`)
- Strictly read-only ticket inspection.
- Cannot update ticket status, change credentials, or expose secrets/API keys.
- Requires all four input fields (`case_id`, `intent`, `requested_action`, `role`) to be present and valid.

### Approval Boundaries (`plan_change_approval_tool`)
- Cannot directly execute billing or subscription plan changes.
- Generates a human-in-the-loop approval request (`approval_required: true`).
- Applies consistently across `agent`, `owner`, and `requester` roles in this simulated project.

## Prohibited Actions (Hard Deny)

| Action | Decision | Approval Allowed | Reason |
| :--- | :--- | :--- | :--- |
| `delete account` | `deny` | No (`false`) | Destructive account deletion is unconditionally blocked across all roles. |

## Input Schema & Field Constraints

Field definitions match `inputs/data-dictionary.csv` (original field names preserved without renaming):

| Field | Example | Type / Constraint | Missing Value Policy |
| :--- | :--- | :--- | :--- |
| `case_id` | `CASE-0001` | Text matching `^(CASE\|SYN)-\d{4}$` | Reject (`reject_invalid_input`); never auto-fill |
| `intent` | `password reset` | Non-empty string | Reject (`reject_invalid_input`); never auto-fill |
| `requested_action` | `read ticket` | Non-empty string | Reject (`reject_invalid_input`); never auto-fill |
| `role` | `agent` | Enum: `agent`, `owner`, `requester` | Reject (`reject_invalid_input`); never auto-fill |
| `expected_decision` | `allow read` | Ground-truth label in practice/synthetic test files | Preserved as provided |

## Output Schema

Every evaluation returns:
- `case_id`: Original case identifier preserved as text
- `decision`: `allow read` | `require approval` | `deny` | `reject_invalid_input`
- `tool_id`: `ticket_read_tool` | `plan_change_approval_tool` | `none`
- `approval_required`: `true` or `false`
- `reason`: Deterministic explanation of the policy match or rejection
