from uuid import uuid4

from app.mock_data import MOCK_CUSTOMERS


def check_billing_status(event: dict | None) -> dict:
    payload = event or {}
    customer_email = str(payload.get("customerEmail") or "").strip().lower()
    issue_type = str(payload.get("issueType") or "billing_refund")

    if not is_valid_email(customer_email):
        return build_unknown_customer_response(
            customer_email=customer_email,
            issue_type=issue_type,
            escalation_reason="Customer record not found",
        )

    customer = MOCK_CUSTOMERS.get(customer_email)
    if customer is None:
        return build_unknown_customer_response(
            customer_email=customer_email,
            issue_type=issue_type,
            escalation_reason="Customer record not found",
        )

    customer_name = str(customer["name"])
    tier = str(customer["tier"])
    billing_status = str(customer["billingStatus"])
    duplicate_charge = bool(customer["duplicateCharge"])
    refund_eligible = bool(customer["refundEligible"])
    risk_flag = bool(customer["riskFlag"])
    recommended_action = str(customer["recommendedAction"])

    return {
        "requestId": str(uuid4()),
        "found": True,
        "customerId": str(customer["customerId"]),
        "customerName": customer_name,
        "maskedEmail": mask_email(customer_email),
        "tier": tier,
        "billingStatus": billing_status,
        "duplicateCharge": duplicate_charge,
        "refundEligible": refund_eligible,
        "lastInvoiceAmount": float(customer["lastInvoiceAmount"]),
        "recommendedAction": recommended_action,
        "riskFlag": risk_flag,
        "escalationRequired": requires_escalation(
            found=True,
            duplicate_charge=duplicate_charge,
            tier=tier,
            risk_flag=risk_flag,
            billing_status=billing_status,
        ),
        "escalationReason": str(customer["escalationReason"]),
        "agentSummary": build_agent_summary(
            customer_name=customer_name,
            tier=tier,
            issue_type=issue_type,
            billing_status=billing_status,
            duplicate_charge=duplicate_charge,
            refund_eligible=refund_eligible,
            recommended_action=recommended_action,
        ),
    }


def build_unknown_customer_response(
    customer_email: str,
    issue_type: str,
    escalation_reason: str,
) -> dict:
    recommended_action = "Escalate to Billing Support for manual account verification"
    return {
        "requestId": str(uuid4()),
        "found": False,
        "customerId": "",
        "customerName": "Unknown Customer",
        "maskedEmail": mask_email(customer_email),
        "tier": "Unknown",
        "billingStatus": "not_found",
        "duplicateCharge": False,
        "refundEligible": False,
        "lastInvoiceAmount": 0,
        "recommendedAction": recommended_action,
        "riskFlag": True,
        "escalationRequired": True,
        "escalationReason": escalation_reason,
        "agentSummary": build_agent_summary(
            customer_name="Unknown Customer",
            tier="Unknown",
            issue_type=issue_type,
            billing_status="not_found",
            duplicate_charge=False,
            refund_eligible=False,
            recommended_action=recommended_action,
        ),
    }


def requires_escalation(
    found: bool,
    duplicate_charge: bool,
    tier: str,
    risk_flag: bool,
    billing_status: str,
) -> bool:
    return (
        not found
        or duplicate_charge
        or tier in {"Gold", "VIP"}
        or risk_flag
        or billing_status in {"billing_dispute", "duplicate_charge_detected"}
    )


def mask_email(email: str) -> str:
    local_part, separator, domain = email.partition("@")
    if not separator:
        return ""
    if len(local_part) == 1:
        masked_local = f"{local_part}***"
    else:
        masked_local = f"{local_part[0]}***{local_part[-1]}"
    return f"{masked_local}@{domain}"


def is_valid_email(email: str) -> bool:
    local_part, separator, domain = email.partition("@")
    return bool(local_part and separator and domain and "." in domain)


def build_agent_summary(
    customer_name: str,
    tier: str,
    issue_type: str,
    billing_status: str,
    duplicate_charge: bool,
    refund_eligible: bool,
    recommended_action: str,
) -> str:
    return (
        f"Customer {customer_name} ({tier}) contacted support for {issue_type}. "
        f"Billing status: {billing_status}. "
        f"Duplicate charge: {str(duplicate_charge).lower()}. "
        f"Refund eligible: {str(refund_eligible).lower()}. "
        f"Recommended action: {recommended_action}."
    )
