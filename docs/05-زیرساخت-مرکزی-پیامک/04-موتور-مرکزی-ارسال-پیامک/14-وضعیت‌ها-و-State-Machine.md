# وضعیت‌های مستقل و انتقال‌ها
| محور | حالت‌ها |
|---|---|
| approval | NOT_REQUIRED/AUTO_APPROVED/PENDING/APPROVED/REJECTED/CANCELLED |
| SLA | RUNNING/PAUSED_OUTSIDE_HOURS/NEAR_DEADLINE/BREACHED/DECIDED |
| execution | REGISTERED/WAITING_APPROVAL/WAITING_SCHEDULE/READY/WAITING_CUSTOMER_CREDIT/QUEUED/PROCESSING/PAUSED/PARTIAL/COMPLETE/CANCELLED |
| acceptance | NOT_SUBMITTED/SUBMITTING/ACCEPTED/REJECTED/UNKNOWN_ACCEPTANCE |
| delivery | NOT_AVAILABLE/PENDING/SENT/DELIVERED/UNDELIVERED/UNKNOWN/CANCELLED |
| polling window | AUTO_ACTIVE/AUTO_EXPIRED/MANUAL_WINDOW_CLOSED |
| finance | INITIAL_DEBIT/ADJUSTED/PENDING_SETTLEMENT/PARTIAL_REFUND/REFUNDED/FINAL_CHARGED/RECONCILIATION_REQUIRED |
Approval SLA never auto-approves. User doesn't see SLA remaining. Scheduled approved not sent. Processing route immutable; pause/resume same route, no reroute. Unknown acceptance no retry unless definitive nonacceptance proved. Unknown DLR after48 no automatic refund for either basis; not DELIVERED or final by inference. Credit top-up alone never transitions WAITING_CUSTOMER_CREDIT to READY.
```mermaid
flowchart TD
 P[Pending approval] -->|approve| A[Approved]
 P -->|reject or cancel| X[Refund unsent]
 A --> T{Due and funded}
 T -->|not due| W[Scheduled]
 W --> T
 T -->|shortfall| C[Credit blocked]
 C -->|explicit authorized resume| T
 T -->|yes| Q[Queued]
 Q --> L[Processing and route locked]
 L --> D[Accepted or partial or unknown]
 D --> F[DLR and settlement]
```
Every transition records actor/time/reason/version. Aggregate computed from recipient rows, complete does not mean delivered to all. Terminal DLR doesn't imply financial final. Dashboard counts by independent dimension.
