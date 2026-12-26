# Dellivery NDR Rescue – Discovery Note

## 1. Problem
Dellivery serves approximately 2,000 D2C brands. Around 18% of cash-on-delivery orders fail on the first delivery attempt. Failure reasons include customer unreachable, incorrect or incomplete address, customer claims they did not order, and customer refusal. Each order converted into RTO costs the brand approximately ₹150–₹200. The current recovery workflow relies on manual customer calls.

## 2. Users
**Primary:** delivery operations team, NDR recovery agents, operations managers.  
**Secondary:** D2C brand operations teams, end customers, TMS operators.

## 3. Proposed workflow
1. Receive an NDR event from the TMS.
2. Identify shipment and failure reason.
3. Start an AI-assisted customer conversation.
4. Detect customer language and intent.
5. Collect structured delivery information.
6. Validate address and pincode where applicable.
7. Confirm the selected action with the customer.
8. Write the outcome back to the TMS.
9. Record the complete shipment timeline.
10. Escalate uncertain cases to a human agent.

## 4. Success metrics
- RTO rate = RTO shipments / total shipments.
- Rescue rate = rescued shipments / eligible NDR shipments.
- Reattempt success rate = successful redeliveries / shipments with a scheduled reattempt.
- Contact rate = customers successfully contacted / customers approached.
- Resolution time = time from NDR creation to outcome.
- Cost per rescue = total recovery cost / rescued shipments.

**Proposed pilot targets (not measured):** contact rate >= 70%; rescue rate >= 30%; zero duplicate reschedules; zero unauthorized customer actions; 100% STOP compliance; complete timeline for every processed shipment. Validate targets against the baseline.

## 5. Scope
**In scope:** TMS NDR ingestion; English, Hindi, Hinglish and Tamil; customer chat; rescheduling; address correction; landmark collection; pincode validation; prepaid conversion; RTO confirmation; opt-out; one reminder; human takeover; operations dashboard; timeline and metrics.

**Out of scope:** actual payment collection; refunds; discounts; unapproved delivery commitments; autonomous changes outside allowed TMS actions.

## 6. Risks and mitigations
| Risk | Mitigation |
|---|---|
| TMS temporary failure | Retry with backoff |
| Duplicate writes | Idempotency keys and persistent operation journal |
| Lost write response | Same-key retry and state verification |
| Incorrect address | Confirm details and validate pincode |
| Language misunderstanding | Language detection and customer confirmation |
| Abusive messages | Polite closure or human escalation |
| Customer opt-out | Immediate STOP handling |
| PII leakage | Mask data in prompts and logs |
| Uncertain intent | Human takeover |

## 7. Operational assumptions
- The TMS is the source of truth.
- Customer identity and shipment association must be validated before action.
- Customers can reject delivery recovery.
- A human operator can take over any conversation.
- All TMS write actions must be auditable.

Validate exact NDR reason codes, dataset schema, brand policies and TMS response structures before production rollout.
