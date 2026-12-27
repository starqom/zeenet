# وضعیت‌ها
```mermaid
flowchart TD
 A[Waiting support] --> B[In review]
 A --> C[Answered]
 B --> C
 C -->|Customer reply| A
 C -->|7 days idle or close| D[Closed]
 A -->|Close| D
 B -->|Close| D
 D -->|Reopen| A
```
تیکت WAITING_SUPPORT/IN_REVIEW/ANSWERED/CLOSED؛ assignee/priority/read state/SLA مستقل. پیام public و internal مستقل، فایل STAGED/SCANNING/CLEAN/REJECTED/ATTACHED/EXPIRED. callback WAITING/IN_PROGRESS/CONTACTED/NO_ANSWER/FOLLOW_UP/CLOSED، هر attempt outcome مستقل. CEO NEW/IN_REVIEW/ANSWERED/CLOSED و referral مستقل. 
قواعد transition سمت سرور و actor/time/reason، auto-close فقط پاسخ داده‌شده پس مهلت و بدون پاسخ جدید، reopen حفظ تاریخچه. تماس انجام شد فقط نتیجه ثبت‌شده کارشناس؛ مختومه الزاماً موفق نیست. CEO reply و close فقط نقش مجاز، no reveal.
