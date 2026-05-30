---
name: install-uta
version: 7.0.0
description: "تثبيت ونشر Uta — منصة وكلاء البرمجة بالذكاء الاصطناعي — على y7os. تشمل التثبيت عبر الحزم (.deb/.rpm)، الإعداد عبر متغيرات البيئة، وتكوين MCP والذاكرة. استخدم هذه المهارة عندما يريد المستخدم تثبيت Uta، أو إعداد بيئة تطوير ذكية، أو تكوين مساعد برمجة محلي."
lang: ar
tags: ["uta", "ai", "coding", "agent", "y7os"]
layer: application
lifecycle: usage
---

# تثبيت Uta على y7os

Uta هي منصة وكلاء البرمجة بالذكاء الاصطناعي — محرر أكواد مع لوحة دردشة ذكية، نظام إضافات، دعم MCP، وذاكرة دائمة.

## المتطلبات

- **نظام التشغيل**: Linux x86_64 (y7os, Ubuntu, Debian, Fedora)
- **الذاكرة**: 1 جيجابايت+
- **المساحة**: 200 ميجابايت
- **الشاشة**: دعم واجهة رسومية (للوضع المكتبي)

## سير عمل التثبيت

```
تقدم المهمة:
- [ ] الخطوة 1: تثبيت Uta
- [ ] الخطوة 2: التحقق من التثبيت
- [ ] الخطوة 3: تهيئة الذاكرة والإضافات
- [ ] الخطوة 4: تشغيل Uta
```

### الخطوة 1: تثبيت Uta

اختر الطريقة المناسبة لنظامك:

**على Debian/Ubuntu/y7os:**
```bash
sudo dpkg -i /path/to/Uta_7.0.0_amd64.deb
# أو
sudo apt install /path/to/Uta_7.0.0_amd64.deb
```

**على Fedora/RHEL:**
```bash
sudo rpm -i /path/to/Uta-7.0.0-1.x86_64.rpm
# أو
sudo dnf install /path/to/Uta-7.0.0-1.x86_64.rpm
```

**التثبيت اليدوي (أي توزيعة):**
```bash
mkdir -p ~/.uta/plugins
cp /path/to/uta ~/.local/bin/
chmod +x ~/.local/bin/uta
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

**عبر حزمة y7os:**
```bash
bash /path/to/y7os/packages/uta/install.sh
```

### الخطوة 2: التحقق من التثبيت

```bash
uta --version
# 7.0.0

# تشغيل واجهة المساعدة
uta --help
```

### الخطوة 3: تهيئة الذاكرة والإضافات

Uta تنشئ قاعدة بيانات الذاكرة تلقائيًا في `~/.uta/memory.db` عند أول تشغيل.

**إعداد متغيرات البيئة (اختياري):**
```bash
# في ~/.bashrc أو ~/.profile
export UTA_BACKEND_URL="http://localhost:8080"
export UTA_PLUGIN_DIR="$HOME/.uta/plugins"
export UTA_DEFAULT_MODEL="qwen3-coder-plus"
```

**إعداد خادم MCP (اختياري):**
```bash
# مثال: إضافة خادم ملفات MCP
export UTA_MCP_SERVERS='[{"name":"filesystem","command":"npx","args":["-y","@modelcontextprotocol/server-filesystem","/"]}]'
```

### الخطوة 4: تشغيل Uta

```bash
# تشغيل الواجهة الرسومية
uta

# تشغيل نموذج سطر الأوامر (بدون واجهة رسومية — قيد التطوير)
# uta --cli
```

## هيكل ملفات Uta على y7os

```
~/
├── .utarc                 # ملف التكوين
├── .uta/
│   ├── memory.db          # قاعدة بيانات الذاكرة (SQLite + FTS5)
│   ├── plugins/           # الإضافات الأصلية (.so)
│   └── sessions/          # جلسات المحادثة

/usr/local/
├── bin/uta                 # الملف التنفيذي
└── share/uta/             # ملفات الدعم (قيد التطوير)
```

## المميزات المضمنة

| الميزة | الوصف |
|--------|-------|
| 🧠 **الذاكرة** | حفظ واسترجاع المحادثات مع بحث FTS5 |
| 🔌 **الإضافات** | تحميل إضافات أصلية بلغة C/Rust |
| 🔗 **MCP** | الاتصال بأي خادم MCP (ملفات، قواعد بيانات، أدوات) |
| 🎨 **السمات** | 5 سمات: Uta Dark, Ocean, Mocha, Matrix, Amber |
| 🔐 **الصلاحيات** | 4 مستويات صلاحية للأدوات |

## استكشاف الأخطاء وإصلاحها

| المشكلة | الحل |
|---------|------|
| `command not found: uta` | تأكد من أن `~/.local/bin` أو مسار التثبيت موجود في PATH |
| الخطأ `libwebkit2gtk` | ثبّت تبعيات WebKit: `sudo apt install libwebkit2gtk-4.1-dev` |
| بطء الأداء | قلل عدد الإضافات أو استخدم نموذجًا أخف |
| تعذر الاتصال بـ MCP | تحقق من صحة الأمر والمدخلات في `UTA_MCP_SERVERS` |

## إلغاء التثبيت

```bash
# حذف الملف التنفيذي
sudo rm /usr/local/bin/uta

# حذف بيانات المستخدم (اختياري)
rm -rf ~/.uta ~/.utarc
```
