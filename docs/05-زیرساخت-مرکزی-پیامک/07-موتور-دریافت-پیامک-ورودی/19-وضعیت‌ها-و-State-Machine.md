# وضعیت‌ها و چرخه
| محور | حالات پیشنهادی |
|---|---|
| account receive | ACTIVE/PAUSED/DEGRADED/ARCHIVED |
| fetch | QUEUED/RUNNING/SUCCESS/PARTIAL/FAILED/UNKNOWN_FETCH/RETRY_WAIT |
| ingress | RECEIVED/DURABLE/NORMALIZED/QUARANTINED/PROCESSED |
| identity | VERIFIED/DUPLICATE/SUSPECTED/CONFLICT/NO_EXTERNAL_ID |
| ownership | ADMIN_ONLY/ENTITLED/REVIEW/REVOKED_CORRECTION |
| view | READ/UNREAD، ARCHIVED/ACTIVE، SOFT_DELETED/VISIBLE مستقل |
| recovery | OPEN/REVIEW/RESOLVED/PARTIAL_UNRECOVERABLE |
```mermaid
flowchart TD
 A[Poll or callback] --> B[Durable ingress]
 B --> C{Identity valid?}
 C -->|duplicate| X[Audit only]
 C -->|new or unresolved| D[Canonical or quarantine]
 D --> E{Historical entitlement verified?}
 E -->|yes| F[Customer projection and notification]
 E -->|no| G[Admin only or review]
 G -->|evidence| E
 A -->|destructive ambiguous| H[Gap review]
```
No cross-tenant read state. soft delete/archive فقط projection. no auto entitlement from fetch time. بازیابی ناقص با برچسب، نه success ساختگی. وضعیت حساب ارسال از دریافت جدا.
