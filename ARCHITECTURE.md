# Dellivery NDR Rescue – Architecture

## 1. System Overview

Dellivery NDR Rescue is a delivery exception management platform designed to help operations teams handle failed delivery attempts (Non-Delivery Reports).

The system connects a web dashboard, FastAPI backend, database, and Dellivery TMS sandbox.

## 2. Architecture Diagram

```mermaid
flowchart TD
    A[Customer / Operations User] --> B[Next.js Frontend]
    B --> C[FastAPI Backend]
    C --> D[Conversation Manager]
    C --> E[Policy Validation]
    C --> F[TMS Client]
    C --> G[(PostgreSQL Database)]
    F --> H[Dellivery TMS Sandbox]
    D --> E
    E --> F
```

## 3. Main Components

### Frontend
- Next.js and React
- TypeScript
- Tailwind CSS
- Dashboard for NDR shipments, conversations, operations, and analytics.

### Backend
- Python
- FastAPI
- SQLAlchemy
- Pydantic
- HTTPX for API communication.

### Database
- PostgreSQL
- Stores conversation and operation records.

### TMS Integration
- Connects to the Dellivery TMS sandbox.
- Retrieves shipment and NDR information.
- Supports controlled delivery recovery operations.
- Uses dry-run and write-enabled safeguards.

## 4. Data Model

### Conversation
- id
- shipment_awb
- customer_message
- detected_intent
- status
- created_at

### TMS Operation
- id
- shipment_awb
- action
- status
- response
- created_at

The database models and actual deployed schema should be treated as the source of truth for field-level details.

## 5. Request Flow

1. The user opens the dashboard.
2. The frontend requests shipment information from FastAPI.
3. The backend retrieves NDR and shipment data from the TMS sandbox.
4. Customer messages are processed by the conversation manager.
5. The policy module validates proposed actions.
6. Approved operations are passed to the TMS client.
7. Operation results are stored and displayed in the dashboard.

## 6. Safety and Reliability

- Policy validation before recovery actions.
- Opt-out handling.
- Dry-run mode to prevent unintended TMS writes.
- Controlled write-enabled configuration.
- Retry handling for eligible read-only requests.
- No automatic replay of write requests.
- Idempotency support for operation requests.

## 7. Design Trade-offs

- FastAPI provides asynchronous API handling and clear endpoint definitions.
- PostgreSQL supports structured and persistent application data.
- A separate TMS client keeps external API communication isolated.
- Policy validation separates business rules from conversation processing.
- Dry-run mode helps test operations without changing shipment records.

## 8. Current Limitations

- Address update is not enabled until pincode serviceability validation is implemented.
- Gemini integration should be considered unimplemented unless an actual model call is configured and verified.
- Production customer messaging and authentication depend on the configured deployment and integrations.

## 9. Future Improvements

- Complete multilingual LLM conversation integration.
- Add human handover workflows.
- Add delivery reminders.
- Expand automated evaluation and monitoring.
- Improve authentication, observability, and production deployment.
