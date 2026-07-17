import uuid

from app.billing_service import check_billing_status, mask_email
from app.models import REQUIRED_RESPONSE_KEYS


def billing_event(customer_email: str) -> dict:
    return {
        "customerEmail": customer_email,
        "issueType": "billing_refund",
        "channel": "web_messaging",
    }


def assert_response_shape(response: dict) -> None:
    assert REQUIRED_RESPONSE_KEYS.issubset(response.keys())
    uuid.UUID(response["requestId"])


def test_duplicate_charge_customer_escalates() -> None:
    response = check_billing_status(billing_event("maria@example.com"))

    assert_response_shape(response)
    assert response["found"] is True
    assert response["customerId"] == "CUST-1001"
    assert response["customerName"] == "Maria Santos"
    assert response["maskedEmail"] == "m***a@example.com"
    assert response["tier"] == "Gold"
    assert response["billingStatus"] == "duplicate_charge_detected"
    assert response["duplicateCharge"] is True
    assert response["refundEligible"] is True
    assert response["lastInvoiceAmount"] == 79.99
    assert response["riskFlag"] is False
    assert response["escalationRequired"] is True
    assert response["escalationReason"] == "Duplicate charge detected"
    assert response["agentSummary"] == (
        "Customer Maria Santos (Gold) contacted support for billing_refund. "
        "Billing status: duplicate_charge_detected. Duplicate charge: true. "
        "Refund eligible: true. Recommended action: Escalate to Billing Support "
        "for refund validation."
    )


def test_normal_billing_customer_self_services() -> None:
    response = check_billing_status(billing_event("john@example.com"))

    assert_response_shape(response)
    assert response["found"] is True
    assert response["customerId"] == "CUST-1002"
    assert response["customerName"] == "John Reyes"
    assert response["tier"] == "Standard"
    assert response["billingStatus"] == "normal"
    assert response["duplicateCharge"] is False
    assert response["refundEligible"] is False
    assert response["riskFlag"] is False
    assert response["escalationRequired"] is False
    assert response["escalationReason"] == ""


def test_vip_customer_escalates() -> None:
    response = check_billing_status(billing_event("vip@example.com"))

    assert_response_shape(response)
    assert response["found"] is True
    assert response["customerId"] == "CUST-1003"
    assert response["customerName"] == "Ana Cruz"
    assert response["tier"] == "VIP"
    assert response["billingStatus"] == "billing_dispute"
    assert response["duplicateCharge"] is False
    assert response["refundEligible"] is True
    assert response["riskFlag"] is True
    assert response["escalationRequired"] is True
    assert response["escalationReason"] == "VIP customer and billing dispute"


def test_unknown_customer_escalates() -> None:
    response = check_billing_status(billing_event("unknown@example.com"))

    assert_response_shape(response)
    assert response["found"] is False
    assert response["customerId"] == ""
    assert response["customerName"] == "Unknown Customer"
    assert response["maskedEmail"] == "u***n@example.com"
    assert response["tier"] == "Unknown"
    assert response["billingStatus"] == "not_found"
    assert response["duplicateCharge"] is False
    assert response["refundEligible"] is False
    assert response["lastInvoiceAmount"] == 0
    assert response["riskFlag"] is True
    assert response["escalationRequired"] is True
    assert response["escalationReason"] == "Customer record not found"


def test_missing_customer_email_returns_not_found_and_escalates() -> None:
    response = check_billing_status({"issueType": "billing_refund", "channel": "web_messaging"})

    assert_response_shape(response)
    assert response["found"] is False
    assert response["customerName"] == "Unknown Customer"
    assert response["maskedEmail"] == ""
    assert response["billingStatus"] == "not_found"
    assert response["riskFlag"] is True
    assert response["escalationRequired"] is True
    assert response["escalationReason"] == "Customer record not found"


def test_email_masking_examples() -> None:
    assert mask_email("maria@example.com") == "m***a@example.com"
    assert mask_email("john@example.com") == "j***n@example.com"
    assert mask_email("vip@example.com") == "v***p@example.com"
    assert mask_email("a@example.com") == "a***@example.com"
    assert mask_email("ab@example.com") == "a***b@example.com"


def test_every_response_includes_required_keys() -> None:
    for customer_email in [
        "maria@example.com",
        "john@example.com",
        "vip@example.com",
        "unknown@example.com",
    ]:
        response = check_billing_status(billing_event(customer_email))
        assert set(response.keys()) == REQUIRED_RESPONSE_KEYS
