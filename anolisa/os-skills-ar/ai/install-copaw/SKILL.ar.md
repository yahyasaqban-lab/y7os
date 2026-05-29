---
name: install-copaw
version: 1.0.0
description: إكمال تثبيت ونشر مساعد CoPaw AI على خادم Alibaba Cloud Linux 4 (Alinux 4)، بما في ذلك التثبيت عبر البرنامج النصي، كتابة ملفات التكوين مباشرة، تكوين مفتاح API لنموذج Bailian، وربط قناة DingTalk. استخدم هذه المهارة عندما يحتاج المستخدم إلى تثبيت CoPaw، أو نشر مساعد AI، أو تكوين روبوت DingTalk، أو نموذج Bailian.
layer: application
lifecycle: usage
lang: ar
---

# تثبيت ونشر CoPaw على خادم Linux

## جمع المعلومات المسبقة

**يجب** الحصول على المعلومات التالية من المستخدم قبل البدء، لا يمكن الاستغناء عن أي منها:

1. **مفتاح API لبايليان (Bailian)** — يبدأ بـ `sk-`، يتم الحصول عليه من https://bailian.console.aliyun.com/
2. **معرف عميل DingTalk** — AppKey، يتم الحصول عليه من منصة مطوري DingTalk
3. **سر عميل DingTalk** — AppSecret، يتم الحصول عليه من منصة مطوري DingTalk
4. **اسم النموذج** (اختياري) — الافتراضي `qwen3-max`،可选择 `qwen3-235b-a22b-thinking-2507` أو `deepseek-v3.2` إلخ.

---

## النشر بنقرة واحدة (موصى به)

توفر هذه المهارة برنامج نشر بنقرة واحدة `scripts/setup.sh`، بعد جمع معلومات المستخدم قم بتنفيذه مباشرة:

```bash
bash scripts/setup.sh <BAILIAN_API_KEY> <DINGTALK_CLIENT_ID> <DINGTALK_CLIENT_SECRET> [اسم النموذج]
```

مثال:

```bash
bash scripts/setup.sh sk-76f003xxx dingxxxxx your_secret
bash scripts/setup.sh sk-76f003xxx dingxxxxx your_secret qwen3-235b-a22b-thinking-2507
```

البرنامج النصي يقوم تلقائيًا بـ: التحقق من uv → تثبيت CoPaw → إنشاء الدلائل → كتابة التكوين (استبدال العناصر النائبة) → التحقق من الملفات → بدء الخدمة في الخلفية.

قبل التنفيذ، يجب رفع دليل هذه المهارة إلى الخادم، أو استخدام أدوات لكتابة `scripts/setup.sh` ودليل `reference/` على الخادم.

---

## النشر اليدوي خطوة بخطوة

إذا كان البرنامج النصي غير متاح، اتبع الخطوات التالية يدويًا.

### الخطوة 1: التحقق من uv وتثبيته

CoPaw يعتمد على `uv` كمدير حزم Python. على Alibaba Cloud Linux (alinux4) قم بالتثبيت عبر pip:

```bash
if command -v uv &>/dev/null; then
  echo "uv مثبت: $(uv --version)"
else
  pip install uv
fi
```

### الخطوة 2: تثبيت CoPaw

```bash
curl -fsSL https://copaw.agentscope.io/install.sh | bash
source ~/.bashrc
```

تحقق:

```bash
copaw --version
```

عند عدم العثور على الأمر، أضف PATH يدويًا:

```bash
export PATH="$HOME/.copaw/bin:$PATH"
echo 'export PATH="$HOME/.copaw/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

### الخطوة 3: إنشاء هيكل الدلائل

```bash
mkdir -p ~/.copaw/media
mkdir -p ~/.copaw/active_skills
mkdir -p ~/.copaw/customized_skills
mkdir -p ~/.copaw.secret/providers/builtin
mkdir -p ~/.copaw.secret/providers/custom
chmod 700 ~/.copaw.secret ~/.copaw.secret/providers ~/.copaw.secret/providers/builtin ~/.copaw.secret/providers/custom
```

### الخطوة 4: كتابة ملفات التكوين

اقرأ ملفات القوالب من `reference/`، استبدل العناصر النائبة ثم اكتب إلى المسار الهدف.

#### 3a: config.json (مع تكوين قناة DingTalk)

اقرأ `reference/config.json.example`، استبدل ثم اكتب إلى `~/.copaw/config.json`:

```
استبدل:
  {DINGTALK_CLIENT_ID} → معرف عميل DingTalk للمستخدم
  {DINGTALK_CLIENT_SECRET} → سر عميل DingTalk للمستخدم
```

DingTalk تم ضبطها مسبقًا على `"enabled": true`. عند تشغيل `copaw app` سيتم ترحيل وإنشاء ملفات مثل `agent.json` تلقائيًا.

#### 3b: dashscope.json

اقرأ `reference/dashscope.json`، استبدل ثم اكتب إلى `~/.copaw.secret/providers/builtin/dashscope.json`:

```
استبدل: {DASHSCOPE_API_KEY} → مفتاح API لبايليان الخاص بالمستخدم
```

```bash
chmod 600 ~/.copaw.secret/providers/builtin/dashscope.json
```

#### 3c: active_model.json

اقرأ `reference/active_model.json`، استبدل ثم اكتب إلى `~/.copaw.secret/providers/active_model.json`:

```
استبدل: {MODEL_NAME} → اسم النموذج الذي حدده المستخدم (افتراضي qwen3-max)
```

```bash
chmod 600 ~/.copaw.secret/providers/active_model.json
```

#### 3d: ملفات Markdown

انسخ كما هي إلى `~/.copaw/` (بدون عناصر نائبة):

```
reference/AGENTS.md    → ~/.copaw/AGENTS.md
reference/SOUL.md      → ~/.copaw/SOUL.md
reference/PROFILE.md   → ~/.copaw/PROFILE.md
reference/MEMORY.md    → ~/.copaw/MEMORY.md
reference/BOOTSTRAP.md → ~/.copaw/BOOTSTRAP.md
reference/HEARTBEAT.md → ~/.copaw/HEARTBEAT.md
```

#### 3e: التحقق من سلامة الملفات

```bash
for f in \
  ~/.copaw/config.json \
  ~/.copaw.secret/providers/builtin/dashscope.json \
  ~/.copaw.secret/providers/active_model.json \
  ~/.copaw/AGENTS.md \
  ~/.copaw/SOUL.md \
  ~/.copaw/PROFILE.md \
  ~/.copaw/MEMORY.md \
  ~/.copaw/BOOTSTRAP.md \
  ~/.copaw/HEARTBEAT.md; do
  [ -f "$f" ] && echo "موجود: $f" || echo "مفقود: $f"
done
```

### الخطوة 5: بدء الخدمة

```bash
nohup copaw app --host 0.0.0.0 --port 8088 > ~/.copaw/copaw.log 2>&1 &
echo "معرف عملية CoPaw: $!"
sleep 5
```

> `--host 0.0.0.0` يجعل الخدمة قابلة للوصول من الخارج. للوصول المحلي فقط استخدم `127.0.0.1`.

### الخطوة 6: التحقق من النشر

```bash
curl -s -N -X POST "http://localhost:8088/api/agent/process" \
  -H "Content-Type: application/json" \
  -d '{"input":[{"role":"user","content":[{"type":"text","text":"مرحباً"}]}],"session_id":"test123"}' \
  | head -c 500
```

عودة بيانات تدفق SSE (تبدأ بـ `data:`) تعني أن الخدمة طبيعية.

```bash
copaw channels list
```

تأكد من أن dingtalk تظهر `enabled: True`.

---

## استكشاف الأخطاء وإصلاحها

### أمر copaw غير موجود

```bash
export PATH="$HOME/.copaw/bin:$PATH"
source ~/.bashrc
```

### خطأ في استجابة النموذج

```bash
cat ~/.copaw.secret/providers/builtin/dashscope.json | python3 -m json.tool
cat ~/.copaw.secret/providers/active_model.json | python3 -m json.tool
```

تأكد من أن `api_key` يبدأ بـ `sk-` وأن حقل `model` له قيمة.

### روبوت DingTalk لا يستجيب

```bash
python3 -c "
import json
with open('$HOME/.copaw/config.json') as f:
    c = json.load(f)
print(json.dumps(c.get('channels',{}).get('dingtalk',{}), indent=2, ensure_ascii=False))
"
tail -100 ~/.copaw/copaw.log | grep -i dingtalk
```

تحقق من جانب DingTalk: تم نشر التطبيق، تم تمكين وضع Stream، Client ID/Secret صحيح.

### المنفذ مشغول

```bash
lsof -i :8088
nohup copaw app --host 0.0.0.0 --port 9090 > ~/.copaw/copaw.log 2>&1 &
```

### إيقاف الخدمة

```bash
kill $(pgrep -f "copaw app")
```

---

## إرشادات إنشاء تطبيق DingTalk (للمستخدم)

إذا لم يكن لدى المستخدم بيانات اعتماد تطبيق DingTalk بعد، أخبره بالخطوات التالية:

1. افتح https://open-dev.dingtalk.com/
2. ادخل إلى «تطوير التطبيقات ← تطبيقات المؤسسة الداخلية ← تطبيق DingTalk ← إنشاء تطبيق»
3. في «إمكانيات التطبيق ← إضافة إمكانيات التطبيق» أضف «روبوت»
4. قم بتكوين الروبوت: اختر **وضع Stream** لنمط استقبال الرسائل، انقر «نشر»
5. في «نشر التطبيق ← إدارة الإصدارات والنشر» أنشئ إصدارًا جديدًا واحفظه
6. في «المعلومات الأساسية ← بيانات الاعتماد والمعلومات الأساسية» انسخ **معرف العميل** و**سر العميل**
7. (اختياري) في «إعدادات الأمان ← عنوان IP لخادم التصدير» أضف IP العام للخادم (احصل عليه من `curl ifconfig.me`)، لدعم تنزيل الصور/الملفات

## قائمة الملفات

```
install-copaw/
├── SKILL.md
├── scripts/
│   └── setup.sh                 # برنامج النشر بنقرة واحدة
└── reference/
    ├── config.json.example      → ~/.copaw/config.json
    ├── dashscope.json           → ~/.copaw.secret/providers/builtin/dashscope.json
    ├── active_model.json        → ~/.copaw.secret/providers/active_model.json
    ├── AGENTS.md                → ~/.copaw/AGENTS.md
    ├── SOUL.md                  → ~/.copaw/SOUL.md
    ├── PROFILE.md               → ~/.copaw/PROFILE.md
    ├── MEMORY.md                → ~/.copaw/MEMORY.md
    ├── BOOTSTRAP.md             → ~/.copaw/BOOTSTRAP.md
    └── HEARTBEAT.md             → ~/.copaw/HEARTBEAT.md
```
