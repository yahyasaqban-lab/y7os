---
name: image-gen
version: 1.0.0
description: "توليد صور من نصوص موجهة عبر DashScope/Qwen. استخدم عند إنشاء أو رسم أو توضيح الصور."
metadata:
  requires:
    bins: ["python3"]
lang: ar
---

# توليد الصور

قم بتشغيل `scripts/generate_image.py` بالنسبة لدليل هذه المهارة.

```bash
python3 SKILL_DIR/scripts/generate_image.py -p "نص موجه" -o output.png [-m model] [-s size]
```

النموذج الافتراضي: `wanx2.1-t2i-turbo`. أيضًا: `wanx2.1-t2i-plus`، `wanx-v1`. الحجم الافتراضي `1024*1024`.

يتطلب متغير البيئة `DASHSCOPE_API_KEY` (أو `QWEN_API_KEY`).
