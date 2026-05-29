---
name: sysom-diagnosis
version: 1.14.0
description: تحليل وتشخيص عميق لمشاكل الذاكرة والشبكة والإدخال/الإخراج والحمل على Linux. تشمل الذاكرة: ارتفاع/نقص الذاكرة، OOM، oom-killer، ذاكرة تطبيقات Java وصورة شاملة للذاكرة (بما في ذلك قوائم انتظار socket وذاكرة TCP). تشمل الشبكة: فقدان الحزم وتقلب زمن الوصول (مكمل لـ memgraph). تشمل الإدخال/الإخراج: إحصائيات القرص والإدخال/الإخراج البطيء. تشمل الحمل: تأخير الجدولة وحمل النظام. يتم إخراج مغلف تشخيص منظم لمواصلة التشغيل الآلي.
layer: application
category: os-ops
lifecycle: operations
tags:
  - os-ops
  - sysom
  - diagnosis
  - ecs
  - memory
  - oom
  - oom-killer
  - نقص الذاكرة
  - سجلات النواة
  - io
  - network
  - load
status: beta
lang: ar
---

# تشخيص SysOM (sysom-diagnosis)

في **`sysom-diagnosis/`** (جذر المهارة) استخدم **`./shared/scripts/osops`** للتشخيص. stdout هو **مغلف JSON**، افتراضيًا **فحص سريع محلي دون استدعاء سحابي**؛ التشخيص المتخصص عن بُعد يتم تشغيله بواسطة **`--deep-diagnosis`** (مجال الذاكرة) أو الأوامر الفرعية **`io`**/`net`/`load``، مع فحص بيئة مدمج.

## السلوك الأساسي للوكيل

1. **محلي أولاً**: شغّل memory quick أولاً، لا تطلب region/instance افتراضيًا.
2. **توجيه النية**:
   - **مجال الذاكرة**: استهلاك مرتفع/صورة شاملة → `memgraph`؛ OOM/oom-killer → `oom`؛ Java → `javamem`؛ غير معروف → `classify`. راجع [memory-routing.md](./references/memory-routing.md).
   - **مجال غير الذاكرة**: إدخال/إخراج/شبكة/حمل → الأوامر الفرعية المقابلة `io`/`net`/`load`، مباشرة إلى التشخيص المتخصص عن بُعد. راجع [non-memory-routing.md](./references/non-memory-routing.md).
3. **اتباع تعليمات المغلف**: اقرأ دائماً `agent.summary` ونفذ `agent.next`. ناتج quick هو مجرد كشف إشارة، عندما يكون `agent.next` يحتوي على أمر يجب تنفيذه أولاً، ثم لخص للمستخدم.
4. **المغلف هو النتيجة**: استنتاجات التشخيص تعتمد على `data` في المغلف، لا حاجة لجمع معلومات إضافية بنفسك.
5. **تأخير الشبكة + تراكم قوائم انتظار socket**: إذا تم تشغيل `net netjitter`/`net packetdrop` وكانت النتائج طبيعية، ولكن `ss` تظهر Send-Q/Recv-Q كبيرة، يجب التبديل إلى `memory memgraph --deep-diagnosis`.

الاتفاقيات الكاملة (دليل التنفيذ، أمان بيانات الاعتماد، تقليل ضوضاء precheck إلخ) راجع [agent-conventions.md](./references/agent-conventions.md).

## إخراج المغلف

مخرجات CLI stdout هي مغلف JSON (`format: sysom_agent`, `version: 3.4`). الوكيل يستهلك مباشرة `agent.summary` (ملخص)، `agent.findings` (مؤشرات رئيسية)، `agent.next` (الأمر التالي، ينفذ في جذر المهارة باستخدام Bash)؛ بيانات الحمولة في `data.routing` و `data.local` و `data.remote`. راجع [output-format.md](./references/output-format.md).

### فحص مسبق / فشل المصادقة

عند فشل المصادقة، يحتوي المغلف على `data.remediation` (precheck مستقل) أو `data.precheck_gate.remediation` (deep-diagnosis مدمج)، اتبع تعليمات المغلف لتوجيه المستخدم لإكمال التكوين. راجع [agent-conventions.md](./references/agent-conventions.md).

## مرجع سريع للأوامر الفرعية

### مجال الذاكرة

| الأمر الفرعي | الإمكانيات | مستند خاص |
|-------------|-----------|-----------|
| `memory memgraph` | صورة شاملة للذاكرة، تشمل ذاكرة TCP وقوائم انتظار socket | [memgraph.md](./references/diagnoses/memgraph.md) |
| `memory oom` | تشخيص OOM / oom-killer | [oomcheck.md](./references/diagnoses/oomcheck.md) |
| `memory javamem` | ذاكرة Java | [javamem.md](./references/diagnoses/javamem.md) |
| `memory classify` | تصنيف شامل (احتياطي عند عدم الوضوح) | التوجيه راجع [memory-routing.md](./references/memory-routing.md) |

### مجال الإدخال/الإخراج

| الأمر الفرعي | الإمكانيات | مستند خاص |
|-------------|-----------|-----------|
| `io iofsstat` | صورة شاملة للإدخال/الإخراج (إحصائيات القرص) | [iofsstat.md](./references/diagnoses/iofsstat.md) |
| `io iodiagnose` | تشخيص عميق للإدخال/الإخراج (بطء الإدخال/الإخراج، زمن الوصول) | [iodiagnose.md](./references/diagnoses/iodiagnose.md) |

### مجال الشبكة

| الأمر الفرعي | الإمكانيات | مستند خاص |
|-------------|-----------|-----------|
| `net packetdrop` | فقدان الحزم (rtrace) | [packetdrop.md](./references/diagnoses/packetdrop.md) |
| `net netjitter` | تقلب زمن الوصول | [netjitter.md](./references/diagnoses/netjitter.md) |

### مجال الحمل

| الأمر الفرعي | الإمكانيات | مستند خاص |
|-------------|-----------|-----------|
| `load delay` | تأخير الجدولة (nosched) | [delay.md](./references/diagnoses/delay.md) |
| `load loadtask` | حمل النظام | [loadtask.md](./references/diagnoses/loadtask.md) |

## بداية سريعة

```bash
cd <sysom-diagnosis>
./shared/scripts/osops memory classify                                          # تصنيف محلي
./shared/scripts/osops memory memgraph                                          # صورة ذاكرة محلية
./shared/scripts/osops memory memgraph --deep-diagnosis --channel ecs --timeout 300  # تشخيص ذاكرة عن بُعد
./shared/scripts/osops io iofsstat --channel ecs --timeout 300                  # صورة إدخال/إخراج
./shared/scripts/osops net packetdrop --channel ecs --region cn-hangzhou --instance i-xxx  # تشخيص فقدان الحزم
./shared/scripts/osops load delay --channel ecs --params '{"duration":30}'      # تأخير الجدولة
```

أمثلة أخرى تحتاج `--region <id> --instance <i-xxx>`. قبل الاستخدام الأول شغّل `./shared/scripts/init.sh`.

## عناصر OpenAPI عن بُعد الثلاثة

| العنصر | الشرح |
|--------|-------|
| الهوية | AK/SK أو RAM Role للمثيل |
| السياسة | `AliyunSysomFullAccess` |
| التفعيل و SLR | تفعيل SysOM من لوحة التحكم؛ SLR راجع [service-linked-role-subaccount.md](./shared/references/service-linked-role-subaccount.md) |

## فهرس المسارات الرئيسية

| الاحتياج | المستند |
|---------|--------|
| توجيه نية الذاكرة ← الأمر الفرعي | [memory-routing.md](./references/memory-routing.md) |
| توجيه الإدخال/الإخراج/الشبكة/الحمل | [non-memory-routing.md](./references/non-memory-routing.md) |
| عقد الاستدعاء عن بُعد / خيارات CLI / البيانات الوصفية | [invoke-diagnosis.md](./references/invoke-diagnosis.md) |
| الصلاحيات / بيانات الاعتماد / الفحص المسبق | [permission-guide.md](./references/permission-guide.md) → [openapi-permission-guide.md](./shared/references/openapi-permission-guide.md) |
| تنسيق مغلف الإخراج | [output-format.md](./references/output-format.md) |
| اتفاقيات سلوك الوكيل | [agent-conventions.md](./references/agent-conventions.md) |
| حقول params لكل تشخيص | [diagnoses/README.md](./references/diagnoses/README.md) |
