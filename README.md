# Genesys Cloud Agentic AI Billing Recovery POC

## Project Summary

This repository contains a straightforward proof of concept for a Genesys Cloud-native Agentic AI billing recovery workflow. The solution demonstrates how a customer billing inquiry can enter through Genesys Cloud Messenger, be classified by an Architect Digital Bot Flow, be enriched through an AWS Lambda-backed Genesys Cloud Data Action, and then be routed either to self-service resolution or to a billing support queue with structured context.

The custom code in this repository is intentionally small. It represents only the external billing or CRM lookup snippet. Genesys Cloud remains the orchestration layer for digital entry, bot flow control, Data Action execution, participant data assignment, and ACD transfer.

## Disclaimer

This document contains no real personally identifiable information, customer records, credentials, organization identifiers, account identifiers, or production endpoint values. Any data in the code or tests is synthetic demonstration data only.

## Objective

The POC shows how Genesys Cloud can support billing recovery scenarios where the system must:

- Capture a billing inquiry from a web messaging conversation.
- Identify whether the case is eligible for self-service.
- Query an external billing or CRM system through a controlled serverless integration.
- Escalate sensitive cases to a live billing support queue.
- Preserve useful case context for the receiving agent through participant data.

## Scope

Included:

- AWS Lambda function implemented in Python 3.11+.
- Mock billing decision service with synthetic records.
- Genesys Cloud Data Action contracts and Velocity templates.
- AWS IAM policy and trust policy examples using placeholder values.
- Unit tests for the Lambda handler and billing decision logic.
- Sample Lambda events for local testing.

Excluded:

- Docker and Docker Compose.
- Database persistence.
- Frontend UI.
- FastAPI runtime.
- Production secrets management.
- Real customer data.

## Architecture

```text
Customer
  |
  v
Genesys Cloud Messenger
  |
  v
AAO Inbound Messaging Flow
  |
  v
AAO Billing Recovery Bot
  |
  v
Genesys Cloud Web Services Data Action
  |
  v
AWS Lambda: aao-billing-recovery-check
  |
  v
Mock Billing / CRM Decision Logic
  |
  +--> Low-risk case: bot provides self-service guidance
  |
  +--> Escalation case: participant data is set and conversation transfers to Billing Support Queue
```

## Responsibility Boundaries

Genesys Cloud owns:

- Digital entry through Messenger.
- Inbound Message Flow routing.
- Digital Bot Flow intent handling.
- Data Action invocation.
- Conversation variables and participant data.
- Decision-based queue transfer.
- Agent context delivery.

AWS Lambda owns:

- Receiving the Data Action payload.
- Looking up synthetic billing records.
- Applying deterministic escalation logic.
- Returning a stable response contract to Genesys Cloud.

The Lambda function does not act as the orchestrator. It is only the external billing or CRM adapter.

## Runtime Design

The Lambda entry point is:

```text
lambda_function.lambda_handler
```

The handler accepts an event from a Genesys Cloud Data Action and returns a JSON-compatible object. The expected input fields are:

- `customerEmail`
- `issueType`
- `channel`

The response includes:

- `requestId`
- `found`
- `customerId`
- `customerName`
- `maskedEmail`
- `tier`
- `billingStatus`
- `duplicateCharge`
- `refundEligible`
- `lastInvoiceAmount`
- `recommendedAction`
- `riskFlag`
- `escalationRequired`
- `escalationReason`
- `agentSummary`

The response shape is intentionally stable so the Architect flow can map values predictably into flow variables and participant data.

## Decision Logic

Escalation is required when at least one of these conditions is true:

- Duplicate charge is detected.
- Customer tier is Gold.
- Customer tier is VIP.
- Risk flag is true.
- Billing status is `billing_dispute`.
- Billing status is `duplicate_charge_detected`.
- Customer record is not found.

Self-service is allowed only for a known, low-risk account that does not trigger the escalation rules.

| Scenario | Result | Routing Outcome |
| --- | --- | --- |
| Duplicate charge | Refund review is recommended | Transfer to Billing Support Queue |
| Standard low-risk billing inquiry | Self-service guidance is allowed | Continue in bot |
| VIP billing dispute | High-touch support is recommended | Transfer to Billing Support Queue |
| Unknown customer | Account cannot be verified | Transfer to Billing Support Queue |
| Missing customer identifier | Account cannot be verified | Transfer to Billing Support Queue |

## Local Setup

Prerequisites:

- Python 3.11 or newer.
- PowerShell, Git Bash, or a comparable terminal.
- AWS CLI for deployment packaging and upload.

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Run tests:

```powershell
python -m pytest tests -q
```

Run a local smoke test:

```powershell
python - <<'PY'
from lambda_function import lambda_handler

event = {
    customerEmail: <synthetic-customer-identifier>,
    issueType: billing_refund,
    channel: web_messaging,
}

print(lambda_handler(event, None))
PY
```

Use synthetic or masked values only when testing.

## AWS Deployment Summary

Create the Lambda function:

- Function name: `aao-billing-recovery-check`
- Runtime: Python 3.11 or newer
- Handler: `lambda_function.lambda_handler`
- Timeout: 10 seconds is sufficient for this POC
- Memory: 128 MB is sufficient for this POC

Package the code:

```powershell
Compress-Archive -Path app,lambda_function.py -DestinationPath lambda_package.zip -Force
```

Upload the package to AWS Lambda through the AWS Console or AWS CLI.

Create or update the Lambda execution role with the AWS managed policy:

```text
AWSLambdaBasicExecutionRole
```

This allows the function to write execution logs to Amazon CloudWatch.

## Genesys Lambda Invocation Role

Genesys Cloud needs permission to invoke the Lambda function. Use the policy templates in the `aws/` folder and replace placeholder values before applying them:

- `<aws-account-id>`
- `<region>`
- `<lambda-function-name>`
- `<genesys-cloud-aws-account-id>`
- `<external-id-from-genesys-cloud>`

The invoke policy grants:

```text
lambda:InvokeFunction
```

The trust policy allows the Genesys Cloud AWS principal to assume the invocation role using an external ID. Keep the external ID private and manage it as a configuration secret.

## Genesys Data Action Configuration

Create a Genesys Cloud Data Action with these values:

- Category: `AWS Lambda`
- Data Action name: `AAO - Check Billing Status Lambda`

## Architect Intents

Recommended intents:

- `BillingRefund`
- `DuplicateCharge`
- `InvoiceQuestion`
- `PaymentIssue`
- `AgentEscalation`

Sample utterances:

- I need help with a billing issue.
- I think I was charged twice.
- Can I get a refund?
- There is a problem with my invoice.
- I need to talk to someone about a payment.

The utterances are intentionally generic and do not include customer identifiers.

## Architect Flow Variables

Recommended flow variables:

- `Flow.customerEmail`
- `Flow.issueType`
- `Flow.channel`
- `Flow.requestId`
- `Flow.customerFound`
- `Flow.customerId`
- `Flow.customerName`
- `Flow.maskedEmail`
- `Flow.customerTier`
- `Flow.billingStatus`
- `Flow.duplicateCharge`
- `Flow.refundEligible`
- `Flow.lastInvoiceAmount`
- `Flow.recommendedAction`
- `Flow.riskFlag`
- `Flow.escalationRequired`
- `Flow.escalationReason`
- `Flow.agentSummary`

Use Genesys Cloud field-level controls and masking practices for any value that could be sensitive in a real deployment.

## Data Action Input Mapping

Map these values into the Data Action request:

| Data Action Input | Architect Source |
| --- | --- |
| `customerEmail` | `Flow.customerEmail` |
| `issueType` | `Flow.issueType` |
| `channel` | `Flow.channel` |

The bot should validate that the customer identifier exists before invoking the action. If validation fails, set an escalation reason and transfer to the billing queue.

## Data Action Output Mapping

Map these Data Action response fields back into Architect flow variables:

| Response Field | Architect Variable |
| --- | --- |
| `requestId` | `Flow.requestId` |
| `found` | `Flow.customerFound` |
| `customerId` | `Flow.customerId` |
| `customerName` | `Flow.customerName` |
| `maskedEmail` | `Flow.maskedEmail` |
| `tier` | `Flow.customerTier` |
| `billingStatus` | `Flow.billingStatus` |
| `duplicateCharge` | `Flow.duplicateCharge` |
| `refundEligible` | `Flow.refundEligible` |
| `lastInvoiceAmount` | `Flow.lastInvoiceAmount` |
| `recommendedAction` | `Flow.recommendedAction` |
| `riskFlag` | `Flow.riskFlag` |
| `escalationRequired` | `Flow.escalationRequired` |
| `escalationReason` | `Flow.escalationReason` |
| `agentSummary` | `Flow.agentSummary` |

## Participant Data

Before transferring to ACD, set participant data so the receiving agent has context. Recommended attributes:

- `aao.requestId`
- `aao.customerFound`
- `aao.customerId`
- `aao.maskedEmail`
- `aao.customerTier`
- `aao.billingStatus`
- `aao.duplicateCharge`
- `aao.refundEligible`
- `aao.riskFlag`
- `aao.escalationRequired`
- `aao.escalationReason`
- `aao.recommendedAction`
- `aao.agentSummary`

Avoid storing raw sensitive values in participant data unless the production data governance model explicitly permits it.

## Bot Flow Sequence

Recommended flow sequence:

1. Detect the customer billing intent.
2. Capture the customer identifier and issue type.
3. Set `Flow.channel` to `web_messaging`.
4. Call `AAO - Check Billing Status Lambda`.
5. Map the Data Action output to flow variables.
6. Evaluate `Flow.escalationRequired`.
7. If false, provide a self-service response using `Flow.recommendedAction`.
8. If true, set participant data and transfer to `Billing Support Queue`.

## Transfer to ACD

Transfer configuration:

- Target queue: `Billing Support Queue`
- Transfer reason: billing recovery escalation
- Context: participant data attributes listed above

Recommended agent-facing summary:

```text
Billing recovery case. Review the participant data attributes for request ID, billing status, escalation reason, refund eligibility, and recommended action.
```

## Failure Handling

If the Data Action fails, times out, or returns an invalid response:

- Set `Flow.escalationRequired` to `true`.
- Set `Flow.escalationReason` to `Billing lookup unavailable`.
- Set participant data with the failure reason.
- Transfer to `Billing Support Queue`.

This keeps the customer experience controlled even when the external lookup is unavailable.

## Test Strategy

Automated tests cover:

- Lambda handler health behavior.
- Duplicate charge escalation.
- Standard low-risk billing response.
- VIP billing dispute escalation.
- Unknown customer escalation.
- Missing customer identifier handling.
- Identifier masking behavior.
- Required response keys.

Run the full suite:

```powershell
python -m pytest tests -q
```

Manual test scenarios:

| Scenario | Expected Result |
| --- | --- |
| Duplicate charge event | Escalation required |
| Standard billing event | Escalation not required |
| VIP escalation event | Escalation required |
| Unknown customer event | Escalation required |
| Missing customer identifier | Escalation required |

## Security and Data Handling

For this POC:

- No database is used.
- No secrets are required by the Lambda code.
- No real customer data is required.
- Sample records are synthetic.
- AWS account IDs, Genesys organization identifiers, and external IDs must remain placeholders in repository files.
- Production deployments should use AWS IAM least privilege and Genesys Cloud integration controls.

For production:

- Store secrets in AWS Secrets Manager or a comparable approved secrets platform.
- Replace mock data with a real CRM or billing integration.
- Apply enterprise logging and redaction standards.
- Define retention rules for participant data.
- Confirm whether customer identifiers may be stored in conversation attributes.
- Add structured CloudWatch metrics and alarms.

## Observability

- Currently using CloudWatch

## Known Limitations

- The billing data is static and synthetic.
- The Lambda function does not call a real CRM or billing platform.
- There is no persistent audit store.
- There is no authentication inside the Lambda handler because invocation security is delegated to AWS IAM and Genesys Cloud integration configuration.

## Features to be added (under construction)

Recommended next steps for a production version:

- Connect the Lambda function to the real billing or CRM API.
- Add request validation and schema enforcement at the integration boundary.
- Add correlation IDs across Genesys Cloud, Lambda, and downstream systems.
- Introduce structured logging with sensitive data redaction.
- Add CloudWatch alarms for failures and latency.
- Add automated deployment through CI/CD.
- Store environment configuration outside source control.
- Add data retention and privacy review for participant data attributes.
- Add queue overflow and after-hours routing logic.
- Add agent script or knowledge article integration for billing recovery handling.

## Project Explanation

I built this as a Genesys Cloud-native Agentic AI orchestration POC. The customer enters through Messenger, the inbound message flow calls a Digital Bot Flow, and the bot handles intent detection, guided data capture, external billing lookup through a Web Services Data Action, and routing decisions. The custom API only represents the customer's external billing or CRM system. The orchestration itself happens inside Genesys Cloud Architect. If the case is low risk, the bot provides a self-service response. If the customer is VIP, has a duplicate charge, or the API cannot verify the account, the flow sets participant data and transfers to the Billing Support Queue with full context for the agent.

For this Lambda-only repository, the same explanation applies with AWS Lambda serving as the external billing or CRM adapter invoked by the Genesys Cloud Data Action.

## Completion Criteria

This POC is complete when:

- The Lambda code returns the expected billing decision contract.
- The unit tests pass locally.
- The AWS Lambda function is deployed with the correct handler.
- Genesys Cloud can invoke the Lambda function through a Data Action.
- The Architect bot maps inputs and outputs correctly.
- Low-risk cases remain in self-service.
- Escalation cases transfer to `Billing Support Queue` with participant data.
- Request method: `POST`
- Function ARN: use the deployed Lambda function ARN
- Authentication: AWS role configured through the Genesys Cloud integration

Use these repository artifacts:

- `genesys/data_action_input_contract.json`
- `genesys/data_action_output_contract.json`
- `genesys/data_action_request_template.vm`
- `genesys/data_action_success_template.vm`

Recommended test input:

```json
{
  customerEmail: <synthetic-customer-identifier>,
  issueType: billing_refund,
  channel: web_messaging
}
```

## Architect Configuration Summary

Create the queue:

Create the Digital Bot Flow:

Create the Inbound Message Flow:

Create or confirm the Data Action:

##

Maintained by jaysangil
