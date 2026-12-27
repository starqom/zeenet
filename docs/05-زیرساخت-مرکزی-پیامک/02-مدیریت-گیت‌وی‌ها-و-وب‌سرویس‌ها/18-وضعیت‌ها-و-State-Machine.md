# وضعیت‌ها و State Machine
محورهای مستقل؛ وضعیت اداری گیت‌وی نباید به معنی سلامت یا تحویل باشد.
| محور | حالت‌ها و انتقال |
|---|---|
| حساب | DRAFT→READY→ACTIVE↔DISABLED→ARCHIVED؛ reactivation با بررسی مجدد |
| توقف dispatch | RUNNING↔PAUSED_MANUAL / PAUSED_OUTAGE / PAUSED_CREDIT / MAINTENANCE؛ ممکن است چند علت همزمان |
| سلامت | UNKNOWN→HEALTHY↔DEGRADED↔DOWN→HEALTHY؛ probe و incident |
| موجودی | UNKNOWN→SUFFICIENT↔LOW/INSUFFICIENT؛ STALE/ERROR جدا |
| قانون مسیر | DRAFT→SCHEDULED/ACTIVE→DISABLED/EXPIRED؛ نسخه جدید برای تغییر |
| کمپین | REGISTERED→WAITING_APPROVAL/SCHEDULED→QUEUED→PROCESSING→PARTIAL/ACCEPTED→DELIVERY_TRACKING→COMPLETE/UNRESOLVED؛ رد/لغو پیش از ارسال |
| بسته | QUEUED→CLAIMED→SUBMITTING→ACCEPTED/PARTIAL/REJECTED/UNKNOWN_ACCEPTANCE؛ RETRY_WAIT فقط عدم پذیرش قطعی |
| گیرنده ارسال | NOT_SUBMITTED→ACCEPTED/REJECTED/UNKNOWN؛ unknown فقط با سند resolve |
| دلیوری | NOT_AVAILABLE/PENDING/SENT→DELIVERED/UNDELIVERED/CANCELLED/UNKNOWN؛ terminal طبق قرارداد؛ conflict→REVIEW |
| مهلت استعلام | AUTO_ACTIVE→AUTO_EXPIRED→MANUAL_WINDOW_CLOSED؛ مستقل از نتیجه دلیوری |
| دریافت | IDLE→FETCHING→COMMITTING→SUCCESS؛ FAILED→BACKOFF→FETCHING؛ GAP→REVIEW |
| مالی | INITIAL_DEBIT→ADJUSTED/PENDING_SETTLEMENT→REFUNDED/PARTIAL/FINAL_CHARGED/RECONCILIATION_REQUIRED |
| مغایرت | OPEN→IN_REVIEW→RESOLVED/DISPUTED |
| گزارش | SCHEDULED→QUEUED→RUNNING→READY/FAILED→EXPIRED |
نام‌ها پیشنهادی. guard: عدم ارسال قبل approval و readiness؛ accepted یا unknown نباید به queued بدون سند برگردد؛ deadline 24/48 بر اساس ارسال واقعی، terminal خودکار استعلام نشود، manual تا 48 مجاز؛ مالی تابع سیاست و ledger نه وضعیت خام. انتقال با actor,event,time,version,reason و optimistic concurrency. حالت کمپین از مجموعه گیرندگان محاسبه و شمارها مستقل؛ COMPLETE به معنی تمام delivered نیست. 
```mermaid
flowchart LR
 Q[Queued] --> S[Submitting]
 S --> A[Accepted]
 S --> R[Rejected]
 S --> U[Unknown acceptance]
 R -->|عدم پذیرش قطعی و خطای موقت| Q
 A --> D[Delivery tracking]
 D --> F[Final or unresolved]
 U -->|سند معتبر| A
 U -->|سند عدم پذیرش| R
```
در قطع ارتباط، state صف پایدار؛ رفع اختلال همه علت‌های pause را خودکار پاک نکند. بایگانی حساب سوابق را حفظ، پیشنهاد استعلام تاریخی تا مهلت. 
