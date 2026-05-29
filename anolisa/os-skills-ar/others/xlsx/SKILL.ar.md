---
name: xlsx
version: 2.0.0
description: "فتح، إنشاء، قراءة، تحليل، تحرير، أو التحقق من صحة ملفات Excel/جداول البيانات (.xlsx، .xlsm، .csv، .tsv). استخدم عندما يطلب المستخدم إنشاء، بناء، تعديل، تحليل، قراءة، التحقق من صحة، أو تنسيق أي جدول بيانات Excel، نموذج مالي، جدول محوري، أو ملف بيانات جدولي. يغطي: إنشاء xlsx جديد من الصفر، قراءة وتحليل الملفات الموجودة، تحرير xlsx موجود بدون فقدان التنسيق، إعادة حساب الصيغ والتحقق من صحتها، وتطبيق معايير التنسيق المالي المهنية."
license: MIT
allowed-tools:
  - Read
  - Write
  - Edit
  - Grep
  - Glob
  - Bash
metadata:
  version: "2.0"
  category: productivity
  sources:
    - ECMA-376 Office Open XML File Formats
    - Microsoft Open XML SDK documentation
lang: ar
---

# مهارة XLSX

تعامل مع الطلب مباشرة. لا تنشئ وكلاء فرعيين. اكتب دائمًا ملف الإخراج الذي يطلبه المستخدم.

## توجيه المهام

| المهمة | الطريقة | الدليل |
|--------|--------|--------|
| **قراءة** — تحليل البيانات الموجودة | `xlsx_reader.py` + pandas | `references/read-analyze.md` |
| **إنشاء** — xlsx جديد من الصفر | قالب XML | `references/create.md` + `references/format.md` |
| **تحرير** — تعديل xlsx موجود | فك XML→تحرير→تعبئة | `references/edit.md` (+ `format.md` إذا لزم التنسيق) |
| **إصلاح** — إصلاح الصيغ المعطلة في xlsx موجود | فك XML→إصلاح عقد `<f>`→تعبئة | `references/fix.md` |
| **التحقق من الصحة** — فحص الصيغ | `formula_check.py` | `references/validate.md` |

## قراءة — تحليل البيانات (اقرأ `references/read-analyze.md` أولاً)

ابدأ بـ `xlsx_reader.py` لاكتشاف البنية، ثم pandas للتحليل المخصص.
لا تعدل ملف المصدر أبدًا.

**قاعدة التنسيق**: عندما يحدد المستخدم عدد المنازل العشرية (مثل "منزلتان عشريتان")، طبق هذا التنسيق على جميع القيم الرقمية — استخدم `f'{v:.2f}'` على كل رقم. لا تخرج `12875` أبدًا عندما يكون `12875.00` مطلوبًا.

**قاعدة التجميع**: احسب دائمًا المجاميع/المتوسطات/الأعداد مباشرة من عمود DataFrame — مثل `df['Revenue'].sum()`. لا تستنتج قيم الأعمدة مرة أخرى قبل التجميع أبدًا.

## إنشاء — قالب XML (اقرأ `references/create.md` + `references/format.md`)

انسخ `templates/minimal_xlsx/` ← حرّر XML مباشرة ← عبّئ بـ `xlsx_pack.py`.
كل قيمة مشتقة **يجب** أن تكون صيغة Excel (`<f>SUM(B2:B9)</f>`) وليست رقمًا ثابتًا أبدًا.
طبق ألوان الخطوط حسب `format.md`.

## تحرير — تحرير XML مباشر (اقرأ `references/edit.md` أولاً)

**هام — قواعد سلامة التحرير:**

1. **لا تنشئ `Workbook()` جديدًا أبدًا** لمهام التحرير. حمّل الملف الأصلي دائمًا.
2. يجب أن يحتوي الإخراج على **نفس الأوراق** كالمدخل (نفس الأسماء، نفس البيانات).
3. عدّل فقط الخلايا المحددة التي تطلبها المهمة — كل شيء آخر يجب أن يبقى دون تغيير.
4. **بعد حفظ output.xlsx، تحقق منه**: افتحه بـ `xlsx_reader.py` أو `pandas` وتأكد من وجود أسماء الأوراق الأصلية وعينة من البيانات الأصلية. إذا فشل التحقق، فقد كتبت الملف الخطأ — أصلحه قبل التسليم.

لا تستخدم أبدًا openpyxl round-trip على الملفات الموجودة (يفسد VBA والجداول المحورية و sparklines).
بدلاً من ذلك: فك ← استخدم البرامج النصية المساعدة ← أعد التعبئة.

**"تعبئة الخلايا" / "إضافة صيغ إلى الخلايا الموجودة" = مهمة تحرير.**
إذا كان ملف الإدخال موجودًا بالفعل وقيل لك أن تملأ أو تحدث أو تضيف صيغًا إلى خلايا محددة، يجب استخدام مسار تحرير XML. لا تنشئ `Workbook()` جديدًا أبدًا.

مثال — املأ B3 بصيغة SUM عبر الأوراق:

```bash
python3 SKILL_DIR/scripts/xlsx_unpack.py input.xlsx /tmp/xlsx_work/
# ابحث عن XML الورقة المستهدفة عبر xl/workbook.xml → xl/_rels/workbook.xml.rels
# ثم استخدم أداة التحرير لإضافة <f> داخل عنصر <c> الهدف:
#   <c r="B3"><f>SUM('Sales Data'!D2:D13)</f><v></v></c>
python3 SKILL_DIR/scripts/xlsx_pack.py /tmp/xlsx_work/ output.xlsx
```

**إضافة عمود** (الصيغ، numfmt، الأنماط تُنسخ تلقائيًا من العمود المجاور):

```bash
python3 SKILL_DIR/scripts/xlsx_unpack.py input.xlsx /tmp/xlsx_work/
python3 SKILL_DIR/scripts/xlsx_add_column.py /tmp/xlsx_work/ --col G \
  --sheet "Sheet1" --header "٪ من الإجمالي" \
  --formula '=F{row}/$F$10' --formula-rows 2:9 \
  --total-row 10 --total-formula '=SUM(G2:G9)' --numfmt '0.0%' \
  --border-row 10 --border-style medium
python3 SKILL_DIR/scripts/xlsx_pack.py /tmp/xlsx_work/ output.xlsx
```

العلامة `--border-row` تطبق حدًا علويًا على جميع الخلايا في ذلك الصف (وليس فقط العمود الجديد). استخدمها عندما تتطلب المهمة حدودًا على غرار المحاسبة في صفوف الإجمالي.

**إدراج صف** (ينقل الصفوف الموجودة، يحدث صيغ SUM، يصلح المراجع الدائرية):

```bash
python3 SKILL_DIR/scripts/xlsx_unpack.py input.xlsx /tmp/xlsx_work/
# هام: ابحث عن الصف --at الصحيح بالبحث عن نص التسمية
# في XML ورقة العمل، وليس باستخدام رقم الصف من الموجه.
# قد يقول الموجه "الصف 5 (إيجار المكتب)" ولكن إيجار المكتب قد يكون
# فعليًا في الصف 4. حدد دائمًا موقع الصف بتسميته النصية أولاً.
python3 SKILL_DIR/scripts/xlsx_insert_row.py /tmp/xlsx_work/ --at 5 \
  --sheet "Budget FY2025" --text A=Utilities \
  --values B=3000 C=3000 D=3500 E=3500 \
  --formula 'F=SUM(B{row}:E{row})' --copy-style-from 4
python3 SKILL_DIR/scripts/xlsx_pack.py /tmp/xlsx_work/ output.xlsx
```

**قاعدة البحث عن الصف**: عندما تقول المهمة "بعد الصف N (التسمية)"، ابحث دائمًا عن الصف بالبحث عن "التسمية" في XML ورقة العمل (`grep -n "التسمية" /tmp/xlsx_work/xl/worksheets/sheet*.xml` أو تحقق من sharedStrings.xml). استخدم رقم الصف الفعلي + 1 لـ `--at`. لا تستدعي `xlsx_shift_rows.py` بشكل منفصل — `xlsx_insert_row.py` يستدعيه داخليًا.

**تطبيق حدود على مستوى الصف** (مثل خط المحاسبة على صف الإجمالي):
بعد تشغيل البرامج النصية المساعدة، طبق الحدود على جميع الخلايا في الصف الهدف، وليس فقط الخلايا المضافة حديثًا.
في `xl/styles.xml`، ألحق `<border>` جديدًا بالنمط المطلوب، ثم ألحق `<xf>` جديدًا في `<cellXfs>` ينسخ `<xf>` الحالي لكل خلية ولكنه يضبط `borderId` الجديد.
طبق فهرس النمط الجديد على كل `<c>` في الصف عبر السمة `s`:

```xml
<!-- في xl/styles.xml، ألحق بـ <borders>: -->
<border>
  <left/><right/><top style="medium"/><bottom/><diagonal/>
</border>
<!-- ثم ألحق بـ <cellXfs> نسخة xf مع borderId الجديد لكل نمط موجود -->
```

**القاعدة الأساسية**: عندما تقول المهمة "أضف حدًا للصف N"، تجاوز جميع الخلايا من A إلى آخر عمود، وليس فقط الخلايا المضافة حديثًا.

**تحرير XML يدويًا** (لأي شيء لا تغطيه البرامج النصية المساعدة):

```bash
python3 SKILL_DIR/scripts/xlsx_unpack.py input.xlsx /tmp/xlsx_work/
# ... حرّر XML بأداة التحرير ...
python3 SKILL_DIR/scripts/xlsx_pack.py /tmp/xlsx_work/ output.xlsx
```

## إصلاح — إصلاح الصيغ المعطلة (اقرأ `references/fix.md` أولاً)

هذه مهمة تحرير. فك ← أصلح عقد `<f>` المعطلة ← عبّئ.
احتفظ بجميع الأوراق والبيانات الأصلية.

## التحقق من الصحة — فحص الصيغ (اقرأ `references/validate.md` أولاً)

شغّل `formula_check.py` للتحقق الثابت. استخدم `libreoffice_recalc.py` لإعادة الحساب الديناميكي عند توفره.

## معيار الألوان المالي

| دور الخلية | لون الخط | الرمز السداسي |
|-----------|---------|-------------|
| إدخال / افتراض ثابت | أزرق | `0000FF` |
| صيغة / نتيجة محسوبة | أسود | `000000` |
| صيغة مرجع عبر الأوراق | أخضر | `00B050` |

## القواعد الأساسية

1. **الصيغة أولاً**: كل خلية محسوبة يجب أن تستخدم صيغة Excel، وليس رقمًا ثابتًا
2. **إنشاء → قالب XML**: انسخ القالب الأدنى، حرّر XML مباشرة، عبّئ بـ `xlsx_pack.py`
3. **تحرير → XML**: لا تستخدم openpyxl round-trip أبدًا. استخدم برامج فك/تحرير/تعبئة
4. **أنتج دائمًا ملف الإخراج** — هذه هي الأولوية رقم 1
5. **تحقق قبل التسليم**: `formula_check.py` رمز الخروج 0 = آمن

## البرامج النصية المساعدة

```bash
python3 SKILL_DIR/scripts/xlsx_reader.py input.xlsx                 # اكتشاف البنية
python3 SKILL_DIR/scripts/formula_check.py file.xlsx --json         # التحقق من صحة الصيغ
python3 SKILL_DIR/scripts/formula_check.py file.xlsx --report      # تقرير موحد
python3 SKILL_DIR/scripts/xlsx_unpack.py in.xlsx /tmp/work/         # فك لتحرير XML
python3 SKILL_DIR/scripts/xlsx_pack.py /tmp/work/ out.xlsx          # إعادة التعبئة بعد التحرير
python3 SKILL_DIR/scripts/xlsx_shift_rows.py /tmp/work/ insert 5 1  # نقل الصفوف للإدراج
python3 SKILL_DIR/scripts/xlsx_add_column.py /tmp/work/ --col G ... # إضافة عمود بصيغ
python3 SKILL_DIR/scripts/xlsx_insert_row.py /tmp/work/ --at 6 ...  # إدراج صف ببيانات
```

## الترخيص

رخصة MIT - حقوق النشر 2026 Alibaba Cloud

بناءً على معيار ECMA-376 Office Open XML File Formats.
