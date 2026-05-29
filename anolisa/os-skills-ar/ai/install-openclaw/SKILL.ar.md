---
name: install-openclaw
version: 1.0.0
description: تثبيت وتكوين OpenClaw على خوادم Linux التي تستخدم مدير الحزم RPM (مثل Alibaba Cloud Linux)، وربط قناة DingTalk ونموذج Alibaba Cloud Bailian (Tongyi Qianwen). استخدم هذه المهارة عندما يحتاج المستخدم إلى نشر OpenClaw، أو تكوين روبوت DingTalk، أو ربط نموذج DashScope/Qwen، أو استكشاف فشل تشغيل بوابة OpenClaw وإصلاحه، أو مواجهة مشاكل في تحميل الإضافات. يتضمن سجلاً كاملاً للمشكلات وهيكل التكوين الصحيح.
layer: application
lifecycle: usage
lang: ar
---

# دليل تثبيت وتكوين OpenClaw (DingTalk + Bailian Qwen)

## هيكل الدليل

```
install-openclaw/
├── SKILL.md                          # هذا الملف، العملية الرئيسية
├── scripts/
│   └── configure_openclaw_dingtalk.py   # برنامج كتابة التكوين (قناة DingTalk)
└── references/
    ├── troubleshooting.md            # جميع المشكلات المعروفة ودليل استكشاف الأخطاء
    └── dingtalk-setup-guide.md       # خطوات تكوين منصة مطوري DingTalk التفصيلية
```

عند مواجهة مشكلة، اطلع أولاً على `references/troubleshooting.md`، وتفاصيل جانب DingTalk راجع `references/dingtalk-setup-guide.md`.

---

## الجزء الأول: تثبيت البيئة

### الخطوة 1: تثبيت Node.js 22

**استخدم مدير الحزم النظامي أولاً (موصى به)**

```bash
# مستودعات Linux تحتوي على Node.js 22
dnf install -y nodejs
node -v && npm -v
```

**طريقة nvm (بديل عندما لا يحتوي المصدر النظامي على Node.js 22)**

```bash
touch ~/.zshrc
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.7/install.sh | bash
source ~/.zshrc
nvm install 22 && nvm use 22 && node -v
```

### الخطوة 2: تثبيت OpenClaw

⚠️ تحقق أولاً من تثبيت git

```bash
dnf install git 
```

```bash
# التثبيت عبر npm
npm i -g openclaw
# إذا كانت السرعة بطيئة، يمكن تحديد مرآة صينية
npm i -g openclaw --registry=https://registry.npmmirror.com
# بديل: استخدم برنامج التثبيت النصي
curl -fsSL https://openclaw.ai/install.sh | bash
```

تحقق من نجاح التثبيت

```bash
openclaw --version
```

---

## الجزء الثاني: تثبيت إضافة DingTalk

```bash
# تثبيت قياسي
openclaw plugins install @soimy/dingtalk

# عند انتهاء المهلة في الشبكة الصينية، أضف المرآة
NPM_CONFIG_REGISTRY=https://registry.npmmirror.com openclaw plugins install @soimy/dingtalk


```

تحقق:

```bash
openclaw plugins list   # يجب أن يتضمن الناتج dingtalk والحالة installed
```

> طريقة إصلاح التثبيت الجزئي بعد انقطاع التثبيت راجع `references/troubleshooting.md` — المشكلة 7.

---

## الجزء الثالث: جمع معلمات التكوين

اجمع المعلومات التالية من المستخدم:

### إلزامي

| المعامل | الشرح | المصدر |
|---------|-------|--------|
| `--dingtalk-client-id` | AppKey تطبيق DingTalk | [منصة مطوري DingTalk](https://open-dev.dingtalk.com/) |
| `--dingtalk-client-secret` | AppSecret تطبيق DingTalk | نفس المصدر |
| `--dashscope-api-key` | مفتاح API لبايليان | [لوحة تحكم بايليان](https://dashscope.console.aliyun.com/) |

### اختياري (له قيمة افتراضية)

| المعامل | القيمة الافتراضية | الشرح |
|---------|-----------------|--------|
| `--model-id` | `qwen3-max-2026-01-23` | إصدار النموذج |
| `--dm-policy` | `open` | سياسة الرسائل الخاصة: `open` / `pairing` / `allowlist` |
| `--group-policy` | `open` | سياسة رسائل المجموعة: `open` / `allowlist` |
| `--message-type` | `markdown` | نوع الرسالة: `markdown` / `card` |
| `--dingtalk-robot-code` | - | رمز الروبوت (عادة نفس AppKey) |
| `--dingtalk-corp-id` | - | معرف المؤسسة |
| `--dingtalk-agent-id` | - | معرف التطبيق |

---

## الجزء الرابع: تنفيذ برنامج التكوين

البرنامج النصي موجود في `scripts/configure_openclaw_dingtalk.py`، يقرأ ويكتب مباشرة `~/.openclaw/openclaw.json` (استراتيجية deep_merge، لا يتجاوز الحقول النظامية الموجودة مثل `plugins.entries` / `installs` / `gateway.auth`).

```bash
python3 /path/to/scripts/configure_openclaw_dingtalk.py \
  --dingtalk-client-id "dingxxxxxx" \
  --dingtalk-client-secret "your-secret" \
  --dashscope-api-key "sk-xxxxxxxx" \
  --model-id "qwen3-max-2026-01-23" \
  --dm-policy "open" \
  --group-policy "open" \
  --message-type "markdown"
```

معلمات إضافية لوضع البطاقة:

```bash
  --message-type "card" \
  --card-template-id "xxxxx-xxxxx-xxxxx.schema" \
  --card-template-key "content"
```

أقسام التكوين التي يكتبها البرنامج النصي: `plugins`، `models`، `agents`، `channels`، `messages`، `commands`، `session`، `gateway.mode`، `skills.load`.

---

## الجزء الخامس: تهيئة البوابة (واجب في التثبيت الأول)

تثبيت البوابة

```bash
openclaw gateway install
```

شغّل doctor لإنشاء `gateway.auth.token`:

```bash
openclaw doctor --fix
```

> **مهم**: `doctor --fix` يكتب فقط `gateway.auth.token`، **لا يكتب `gateway.mode`**.
> برنامج التكوين يكتب تلقائيًا `gateway.mode: "local"`، ولكن إذا تخطيت البرنامج النصي ووصلت إلى هذه الخطوة مباشرة، فشل تشغيل البوابة.
> راجع `references/troubleshooting.md` — المشكلة 1.

بعد doctor، تأكد من وجود ما يلي في `openclaw.json`:

```json
"gateway": {
  "mode": "local",
  "auth": { "mode": "token", "token": "..." }
}
```

---

## الجزء السادس: بدء التشغيل والتحقق

```bash
openclaw gateway restart
ss -tlnp | grep 18789          # يجب رؤية استماع المنفذ
openclaw gateway status
```

إذا كان المنفذ لا يستمع، شغّل فورًا:

```bash
openclaw gateway run --verbose 2>&1 | head -5   # عرض الخطأ الفعلي
```

الأسباب الشائعة وطرق الإصلاح راجع `references/troubleshooting.md`.

---

## الجزء السابع: تكوين منصة مطوري DingTalk

بعد تنفيذ برنامج التكوين، أخبر المستخدم بإكمال الإعدادات التالية في جانب DingTalk:

1. قم بزيارة [منصة مطوري DingTalk](https://open-dev.dingtalk.com/) وأنشئ **تطبيق مؤسسة داخلي**
2. أضف إمكانية «روبوت»، واختر **وضع Stream** لنمط استقبال الرسائل
3. في إدارة الصلاحيات، فعّل: `Card.Instance.Write`، `Card.Streaming.Write`، إرسال رسائل الروبوت، رفع ملفات الوسائط
4. انشر التطبيق

الخطوات التفصيلية راجع `references/dingtalk-setup-guide.md`.

---

## مراجعة سريعة لإدارة الخدمة

| العملية | الأمر |
|---------|-------|
| إعادة التشغيل | `openclaw gateway restart` |
| الإيقاف | `openclaw gateway stop` |
| الحالة | `openclaw gateway status` |
| فحص الصحة | `openclaw gateway health` |
| تصحيح أمامي | `openclaw gateway run --verbose` |
| تحديث الإضافة | `openclaw plugins update dingtalk` |
| تحديث الإضافة (داخل الصين) | `NPM_CONFIG_REGISTRY=https://registry.npmmirror.com openclaw plugins update dingtalk` |

---

## هيكل مرجعي كامل لـ openclaw.json

```json
{
  "meta": { "lastTouchedVersion": "...", "lastTouchedAt": "..." },
  "wizard": { "lastRunAt": "...", "lastRunVersion": "...", "lastRunCommand": "doctor", "lastRunMode": "local" },
  "gateway": {
    "mode": "local",
    "auth": { "mode": "token", "token": "..." }
  },
  "plugins": {
    "enabled": true,
    "allow": ["dingtalk"],
    "entries": { "dingtalk": { "enabled": true } },
    "installs": { "dingtalk": { "source": "npm", "spec": "@soimy/dingtalk", ... } }
  },
  "models": {
    "mode": "merge",
    "providers": {
      "bailian": {
        "baseUrl": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "apiKey": "sk-...",
        "api": "openai-completions",
        "models": [{ "id": "qwen3-max-2026-01-23", "name": "qwen3-max-thinking", "reasoning": false, "input": ["text"], "cost": { "input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0 }, "contextWindow": 262144, "maxTokens": 65536 }]
      }
    }
  },
  "agents": {
    "defaults": {
      "model": { "primary": "bailian/qwen3-max-2026-01-23" },
      "models": { "bailian/qwen3-max-2026-01-23": { "alias": "qwen3-max-thinking" } },
      "maxConcurrent": 4,
      "subagents": { "maxConcurrent": 8 }
    }
  },
  "channels": {
    "dingtalk": {
      "enabled": true,
      "clientId": "dingxxxxxx",
      "clientSecret": "...",
      "dmPolicy": "open",
      "groupPolicy": "open",
      "debug": false,
      "messageType": "markdown",
      "allowFrom": ["*"]
    }
  },
  "messages": { "ackReactionScope": "group-mentions" },
  "commands": { "native": "auto", "nativeSkills": "auto", "restart": true, "ownerDisplay": "raw" },
  "session": { "dmScope": "per-channel-peer" },
  "skills": {
    "load": {
      "extraDirs": ["/usr/share/anolisa/skills"]
    }
  }
}
```
