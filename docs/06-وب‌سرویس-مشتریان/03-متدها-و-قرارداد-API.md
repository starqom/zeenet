# متدها و قرارداد مفهومی API
مسیرهای زیر نمونه طراحی‌اند، نه URL فعال یا قرارداد قطعی. نسخه‌گذاری پیشنهاد /api/v1 و JSON، HTTP semantics مشخص.
| عملیات | مسیر نمونه | ورودی/خروجی |
|---|---|---|
| ارسال تکی | POST /messages/single | sender_id,to,text,client_request_id → campaign_id,status |
| گروهی | POST /messages/bulk | sender_id,recipients[],text → campaign_id |
| نظیر به نظیر | POST /messages/personalized | sender_id,items[{to,text}] → campaign_id |
| الگو | POST /messages/template | template_id,recipients,parameters → campaign_id |
| دلیوری | GET /messages/{id}/status | شناسه زی نت، وضعیت/گیرندگان با pagination |
| موجودی | GET /balance | اعتبار کیف پول کاربر، واحد و زمان |
| تعرفه | GET /tariffs | نرخ فروش مسیرهای مجاز، نه خرید |
| خطوط | GET /senders | فقط خطوط API مجاز حساب |
| پیام ورودی | GET /inbox | فیلتر/صفحه‌بندی فقط entitlement تاریخی |
| Webhook | تنظیم و ارسال رویداد آینده | event_id, type, campaign_id, status, timestamp |
POST ارسال به معنی ثبت/پذیرش در صف نه تحویل. هیچ شناسه یا credential پرووایدر افشا نشود. شناسه زی نت رشته، مبلغ ریال دقیق، timestamp ISO. خط عادی باید به حساب مجاز و کانال API فعال، الگو با binding مدیریتی. API key مجوز متد جدا ندارد؛ اعتبار حساب و قواعد عملیات اعمال شود. 
## قرارداد پیشنهادی
خطا schema code/message/request_id/details مجاز؛ 401 کلید نامعتبر/منقضی، 403 مجوز، 400/422 validation، 409 idempotency conflict، 429 محافظت سراسری، 503 اختلال در پذیرش درخواست. اگر درخواست در صف پذیرفته شده پاسخ accepted و شناسه، نه 503 مبهم. idempotency key scoped user+operation، payload hash و پاسخ اولیه برای retry؛ همان key با payload متفاوت رد. TTL idempotency و محدودیت حجم/صفحه و نسخه نهایی باز. اعتبار و نرخ قبل ثبت، کسر اتمی؛ زمان‌دار نرخ زمان ارسال؛ جزئیات در موتور مرکزی. 
