# محورهای وضعیت و انتقال
| محور | حالات |
|---|---|
| پذیرش ارسال | ACCEPTED/REJECTED/UNKNOWN_ACCEPTANCE |
| دلیوری | PENDING/SENT/DELIVERED/UNDELIVERED/PARTIALLY_DELIVERED/UNKNOWN/... |
| پیگیری | AUTO_ACTIVE/AUTO_PAUSED/AUTO_EXPIRED/MANUAL_CLOSED/TERMINAL_STOP |
| query job | QUEUED/RUNNING/SUCCESS/PARTIAL/RETRY_WAIT/FAILED/EXPIRED |
| finance | INITIAL_DEBIT/PENDING_SETTLEMENT/REFUNDED/PARTIAL_REFUND/FINAL_CHARGED/RECONCILIATION_REQUIRED |
| reconciliation | OPEN/REVIEW/RESOLVED/DISMISSED |
```mermaid
flowchart TD
 A[Accepted ref] --> B[Auto polling or callback]
 B --> C{Valid terminal?}
 C -->|yes| D[Stop auto and settlement rules]
 C -->|no before 24h| B
 C -->|no at 24h| E[Manual window]
 E -->|valid result within 48h| D
 E -->|unresolved at 48h| F[Close manual and reconcile]
 D -->|late conflict| F
```
Pause فقط مسیر دلیوری حساب، deadline ادامه دارد. Manual terminal تا۴۸ با کنترل و بدون reset، conflict بعد terminal → review. Unknown در۴۸ نه DELIVERED، نه UNDELIVERED، نه عودت خودکار. نتیجه مالی دیررس فقط review. وضعیت query error از delivery state جدا. Part aggregate فقط evidence کامل؛ همه انتقال‌ها actor/time/version و audit.
