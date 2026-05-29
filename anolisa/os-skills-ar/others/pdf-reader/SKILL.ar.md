---
name: pdf-reader
version: 1.0.0
description: "استخراج النص من ملفات PDF. استخدم عند قراءة أو تحليل أو معالجة ملفات PDF."
metadata:
  requires:
    bins: ["python3"]
lang: ar
---

# قارئ PDF

قم بتشغيل `scripts/read_pdf.py` بالنسبة لدليل هذه المهارة.

```bash
python3 SKILL_DIR/scripts/read_pdf.py -f <pdf_path> [options]
```

الخيارات: `-p "1-5,7"` نطاق الصفحات، `--format json` إخراج منظم، `--metadata` تضمين معلومات المستند، `-m 8000` الحد الأقصى للأحرف.

الإعداد: `pip install PyMuPDF`
