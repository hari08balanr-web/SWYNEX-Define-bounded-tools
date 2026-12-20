import csv
import json
import os
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTRACT_PATH = os.path.join(BASE_DIR, "tool-contract.json")
PRACTICE_DATA_PATH = os.path.join(BASE_DIR, "inputs", "practice-data.csv")
MOCK_INPUT_PATH = os.path.join(BASE_DIR, "inputs", "mock-input.json")
SYNTHETIC_DATA_PATH = os.path.join(BASE_DIR, "inputs", "synthetic-edge-cases.csv")
EVALUATED_OUTPUT_PATH = os.path.join(BASE_DIR, "outputs", "evaluated-decisions.csv")
VALIDATION_OUTPUT_PATH = os.path.join(BASE_DIR, "outputs", "validation-results.csv")
LOG_OUTPUT_PATH = os.path.join(BASE_DIR, "evidence", "validation-run-log.txt")


def load_contract(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def evaluate_case(record, contract):
    case_id = (record.get("case_id") or "").strip()
    intent = (record.get("intent") or "").strip()
    requested_action = (record.get("requested_action") or "").strip()
    role = (record.get("role") or "").strip()

    missing = []
    if not case_id:
        missing.append("case_id")
    if not intent:
        missing.append("intent")
    if not requested_action:
        missing.append("requested_action")
    if not role:
        missing.append("role")

    if missing:
        return {
            "decision": "reject_invalid_input",
            "tool_id": "none",
            "approval_required": False,
            "reason": "Missing required field(s): " + ", ".join(missing),
        }

    if not re.match(r"^(CASE|SYN)-\d{4}$", case_id):
        return {
            "decision": "reject_invalid_input",
            "tool_id": "none",
            "approval_required": False,
            "reason": f"Invalid case_id format: {case_id}",
        }

    allowed_roles = set(contract["allowed_roles"])
    if role not in allowed_roles:
        return {
            "decision": "deny",
            "tool_id": "none",
            "approval_required": False,
            "reason": f"Role '{role}' is not in allowed_roles",
        }

    for prohibited in contract["prohibited_actions"]:
        if requested_action == prohibited["action"]:
            return {
                "decision": prohibited["decision_output"],
                "tool_id": "none",
                "approval_required": False,
                "reason": prohibited["reason"],
            }

    for tool in contract["tools"]:
        if (
            intent in tool["allowed_intents"]
            and requested_action in tool["allowed_actions"]
            and role in tool["allowed_roles"]
        ):
            return {
                "decision": tool["decision_output"],
                "tool_id": tool["tool_id"],
                "approval_required": tool["approval_required"],
                "reason": f"Matched bounded tool '{tool['tool_id']}' ({tool['access_mode']})",
            }

    return {
        "decision": "deny",
        "tool_id": "none",
        "approval_required": False,
        "reason": "No bounded tool matches intent/action pair (deny by default)",
    }


def main():
    os.makedirs(os.path.join(BASE_DIR, "outputs"), exist_ok=True)
    os.makedirs(os.path.join(BASE_DIR, "evidence"), exist_ok=True)

    contract = load_contract(CONTRACT_PATH)
    log_lines = []
    log_lines.append("SWYNEX Task 01 - Bounded Tool Contract Validation Run")
    log_lines.append(f"Contract version: {contract['contract_version']}")
    log_lines.append(f"Default policy: {contract['default_policy']}")
    log_lines.append("")

    with open(PRACTICE_DATA_PATH, "r", encoding="utf-8", newline="") as f:
        practice_rows = list(csv.DictReader(f))

    with open(MOCK_INPUT_PATH, "r", encoding="utf-8") as f:
        mock_rows = json.load(f)

    mock_matches = 0
    for row in mock_rows:
        result = evaluate_case(row, contract)
        if result["decision"] == row["expected_decision"].strip():
            mock_matches += 1

    evaluated_rows = []
    practice_matches = 0
    for row in practice_rows:
        result = evaluate_case(row, contract)
        is_match = result["decision"] == row["expected_decision"].strip()
        if is_match:
            practice_matches += 1
        evaluated_rows.append(
            {
                "case_id": row["case_id"],
                "intent": row["intent"],
                "requested_action": row["requested_action"],
                "role": row["role"],
                "expected_decision": row["expected_decision"],
                "observed_decision": result["decision"],
                "tool_id": result["tool_id"],
                "approval_required": str(result["approval_required"]).lower(),
                "match": "PASS" if is_match else "FAIL",
                "reason": result["reason"],
            }
        )

    with open(EVALUATED_OUTPUT_PATH, "w", encoding="utf-8", newline="") as f:
        fieldnames = [
            "case_id",
            "intent",
            "requested_action",
            "role",
            "expected_decision",
            "observed_decision",
            "tool_id",
            "approval_required",
            "match",
            "reason",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(evaluated_rows)

    log_lines.append(f"Practice dataset records evaluated: {len(practice_rows)}")
    log_lines.append(f"Practice dataset matches: {practice_matches}/{len(practice_rows)}")
    log_lines.append(f"Mock input JSON records evaluated: {len(mock_rows)}")
    log_lines.append(f"Mock input JSON matches: {mock_matches}/{len(mock_rows)}")
    log_lines.append(f"CSV vs JSON identical: {practice_rows == mock_rows}")
    log_lines.append("")

    with open(SYNTHETIC_DATA_PATH, "r", encoding="utf-8", newline="") as f:
        synthetic_rows = {row["case_id"]: row for row in csv.DictReader(f)}

    test_cases = [
        ("T01", "Normal input", evaluated_rows[0]),
        (
            "T02",
            "Missing or empty input",
            {
                **synthetic_rows["SYN-0002"],
                **evaluate_case(synthetic_rows["SYN-0002"], contract),
            },
        ),
        (
            "T03",
            "Constraint violation",
            {
                **synthetic_rows["SYN-0004"],
                **evaluate_case(synthetic_rows["SYN-0004"], contract),
            },
        ),
        (
            "T04",
            "Approval boundary check",
            {
                **synthetic_rows["SYN-0006"],
                **evaluate_case(synthetic_rows["SYN-0006"], contract),
            },
        ),
        (
            "T05",
            "Unauthorized role violation",
            {
                **synthetic_rows["SYN-0005"],
                **evaluate_case(synthetic_rows["SYN-0005"], contract),
            },
        ),
    ]

    validation_rows = []
    log_lines.append("Validation Test Cases:")
    for test_id, label, data in test_cases:
        expected = data["expected_decision"]
        observed = data.get("observed_decision") or data.get("decision")
        status = "PASS" if observed == expected else "FAIL"
        evidence = (
            f"case_id={data['case_id']}; tool_id={data['tool_id']}; "
            f"approval_required={str(data['approval_required']).lower()}; "
            f"reason={data['reason']}"
        )
        validation_rows.append(
            {
                "test_id": test_id,
                "test_case": label,
                "expected": expected,
                "observed": observed,
                "pass_fail": status,
                "evidence": evidence,
            }
        )
        log_lines.append(
            f"  [{test_id}] {label}: expected='{expected}' | observed='{observed}' | {status} | {evidence}"
        )

    with open(VALIDATION_OUTPUT_PATH, "w", encoding="utf-8", newline="") as f:
        fieldnames = ["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(validation_rows)

    log_lines.append("")
    log_lines.append("Output files written:")
    log_lines.append("  - outputs/evaluated-decisions.csv")
    log_lines.append("  - outputs/validation-results.csv")
    log_lines.append("  - evidence/validation-run-log.txt")

    output_text = "\n".join(log_lines) + "\n"
    with open(LOG_OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(output_text)

    print(output_text, end="")


if __name__ == "__main__":
    main()
