from app.billing_service import check_billing_status


def lambda_handler(event, context):
    """
    AWS Lambda entry point invoked by Genesys Cloud AWS Lambda Data Action.

    Expected event:
    {
        "customerEmail": "maria@example.com",
        "issueType": "billing_refund",
        "channel": "web_messaging"
    }
    """
    return check_billing_status(event or {})
