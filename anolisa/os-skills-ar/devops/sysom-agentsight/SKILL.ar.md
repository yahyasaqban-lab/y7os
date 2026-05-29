---
name: agentsight
description: الاستعلام عن بيانات استهلاك التوكن، وبيانات توفير (تحسين) التوكن، وأحداث التدقيق، وأحداث انقطاع الجلسة من منصة AgentSight عبر سطر الأوامر أو لوحة المعلومات (واجهة الويب). استخدم هذه المهارة عندما يسأل المستخدم عن استخدام التوكن، الإنفاق، اتجاهات الاستهلاك، توفير التوكن، تأثير التحسين، استدعاءات LLM، تدقيق سلوك العمليات، أو عن انقطاع الجلسة، خلل الوكيل، أخطاء LLM وغيرها من أحداث الانقطاع.
lang: ar
---

# لوحة المعلومات (واجهة الويب)

توفر AgentSight لوحة معلومات ويب (واجهة أمامية) لعرض استهلاك التوكن وتاريخ الجلسات بشكل مرئي.

**طريقة الوصول:**
- وصول عن بُعد: `http://<server-ip>:7396` (تأكد من فتح المنفذ في مجموعة الأمان)
- وصول محلي: `http://127.0.0.1:7396`

**الميزات:**
- رسم بياني لاتجاه استهلاك التوكن (يومي/ساعي)
- تصفح تاريخ الجلسات
- عرض تفاصيل استدعاءات LLM
- دعم التصفية حسب النطاق الزمني والعملية

**بدء الخدمة:**
```bash
# إذا كانت الخدمة غير قيد التشغيل، ابدأها
sudo systemctl start agentsight

# عرض حالة الخدمة
sudo systemctl status agentsight
```

---

# الاستعلام عن التوكن

## الأوامر الشائعة

| الأمر | الشرح |
|-------|--------|
| `/usr/local/bin/agentsight token --period today` | استهلاك اليوم |
| `/usr/local/bin/agentsight token --period yesterday` | استهلاك الأمس |
| `/usr/local/bin/agentsight token --hours 3` | آخر 3 ساعات |
| `/usr/local/bin/agentsight token --period today --compare` | مقارنة اليوم vs الأمس |

## مثال على الناتج

```
استهلك اليوم 125,000 توكن، بزيادة 27% عن الأمس (98,000).

الإدخال: 125,000 | الإخراج: 85,000
```

---

# الاستعلام عن التدقيق

## الأوامر الشائعة

| الأمر | الشرح |
|-------|--------|
| `/usr/local/bin/agentsight audit` | أحداث آخر 24 ساعة |
| `/usr/local/bin/agentsight audit --last 48` | آخر 48 ساعة |
| `/usr/local/bin/agentsight audit --pid 12345` | عملية محددة |
| `/usr/local/bin/agentsight audit --type llm` | استدعاءات LLM فقط |
| `/usr/local/bin/agentsight audit --type process` | سلوك العمليات فقط |
| `/usr/local/bin/agentsight audit --summary` | إحصائيات موجزة |
| `/usr/local/bin/agentsight audit --summary --last 72` | ملخص آخر 72 ساعة |
| `/usr/local/bin/agentsight audit --json` | تنسيق JSON |

## مثال على الناتج

**الناتج الموجز:**
```
=== ملخص التدقيق (آخر 24 ساعة) ===

استدعاءات LLM:        42
إجراءات العمليات:     128

المزودون:
  OpenAI: 35 استدعاء
  Anthropic: 7 استدعاء

أهم الأوامر:
  python agent.py: 25 مرة
  node server.js: 17 مرة
```

**قائمة الأحداث (JSON):**
```json
{"event_type":"llm_call","pid":1234,"comm":"python",
 "extra":{"provider":"OpenAI","model":"gpt-4o","input_tokens":1500,"output_tokens":800}}
```

## أنواع الأحداث

| النوع | الحقول |
|-------|--------|
| `llm_call` | provider, model, input_tokens, output_tokens, request_path, response_status, is_sse |
| `process_action` | filename, args, exit_code |

---

# الاستعلام عن انقطاع الجلسة

قاعدة البيانات: `/var/log/sysak/.agentsight/interruption_events.db`

أنواع الانقطاع: `llm_error`، `sse_truncated`، `context_overflow`، `agent_crash`، `token_limit`
مستويات الخطورة: `critical` > `high` > `medium` > `low`

استخدم `/usr/local/bin/agentsight interruption --help` لعرض جميع الأوامر الفرعية والمعاملات.

---

# الاستعلام عن توفير التوكن

`GET /api/token-savings` — المعاملات: `start_ns`، `end_ns`، `agent_name`؛ مصدر البيانات: `genai_events.db` + `~/.tokenless/stats.db`
`GET /api/agent-names` — الحصول على قائمة قيم `agent_name` المتاحة

---

# ملاحظات هامة

- تخزين البيانات: `/var/log/sysak/.agentsight/agentsight.db` (SQLite)
- الاحتفاظ الافتراضي: 7 أيام
- الطابع الزمني: طابع Unix زمني بمستوى النانو ثانية
- الصلاحيات: يحتاج صلاحيات root لتشغيل eBPF
