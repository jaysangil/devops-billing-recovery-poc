import uuid

from app.models import REQUIRED_RESPONSE_KEYS
from lambda_function import lambda_handler


def test_lambda_handler_returns_valid_response_for_normal_event() -> None:
    response = lambda_handler(
        {
            "customerEmail": "john@example.com",
            "issueType": "billing_refund",
            "channel": "web_messaging",
        },
        None,
    )

    assert REQUIRED_RESPONSE_KEYS.issubset(response.keys())
    uuid.UUID(response["requestId"])
    assert response["found"] is True
    assert response["customerId"] == "CUST-1002"
