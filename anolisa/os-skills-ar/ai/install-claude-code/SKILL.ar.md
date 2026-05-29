---
name: install-claude-code-linux
version: 1.0.0
description: قم بتثبيت وتكوين Claude Code على أنظمة Linux القائمة على RPM (مثل Alibaba Cloud Linux) مع طرق احتياطية متعددة (المثبت الأصلي، npm، nvm+npm). يتضمن قالب تكوين DashScope/Qwen API. استخدم عندما يطلب المستخدم تثبيت Claude Code CLI، أو إعداد Claude Code CLI، أو تكوين Claude Code مع نقطة نهاية API مخصصة على أنظمة Linux القائمة على RPM.
layer: application
lifecycle: usage
lang: ar
---

# تثبيت Claude Code على Alinux 4

## متطلبات النظام

- **نظام التشغيل**: Linux
- **الذاكرة**: 4 جيجابايت+
- **الشبكة**: يتطلب اتصالاً بالإنترنت
- **الصدفة**: Bash
- **مدير الحزم**: dnf

## سير عمل التثبيت

انسخ قائمة الفحص هذه وتابع التقدم:

```
تقدم المهمة:
- [ ] الخطوة 1: فحص النظام وتثبيت المتطلبات الأساسية
- [ ] الخطوة 2: تثبيت Claude Code (جرب الطرق بالترتيب)
- [ ] الخطوة 3: التحقق من التثبيت
- [ ] الخطوة 4: تكوين مزود API
- [ ] الخطوة 5: اختبار التشغيل
```

### الخطوة 1: فحص النظام وتثبيت المتطلبات الأساسية

Alinux 4 يستخدم dnf كمدير حزم. تأكد أولاً من توفر التبعيات الأساسية:

```bash
# تأكيد إصدار النظام
cat /etc/os-release

# تثبيت التبعيات الأساسية
sudo dnf install -y curl git tar gzip glibc libstdc++
```

### الخطوة 2: تثبيت Claude Code

جرب هذه الطرق **بالترتيب**. انتقل إلى التالية فقط إذا فشلت السابقة.

**الطريقة أ: المثبت الأصلي (موصى به)**

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

الطريقة الرسمية الموصى بها، تحديث تلقائي في الخلفية، لا يتطلب Node.js.

لتثبيت إصدار محدد:

```bash
curl -fsSL https://claude.ai/install.sh | bash -s 1.0.58
```

لتثبيت القناة المستقرة:

```bash
curl -fsSL https://claude.ai/install.sh | bash -s stable
```

بعد التثبيت تأكد من أن `~/.local/bin` موجود في PATH:

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

**الطريقة ب: التثبيت العام عبر npm (احتياطي)**

يتطلب Node.js 18+. إصدار Node.js من المصدر الافتراضي لـ Alinux 4 قد يكون منخفضًا، يُوصى بتأكيد الإصدار أولاً:

```bash
node --version
```

إذا كان >= 18، قم بالتثبيت مباشرة:

```bash
npm install -g @anthropic-ai/claude-code
```

لا تستخدم `sudo npm install -g` — يسبب مشاكل في الصلاحيات. إذا حصلت على أخطاء `EACCES`، أصلح بادئة npm:

```bash
mkdir -p ~/.npm-global
npm config set prefix '~/.npm-global'
echo 'export PATH="$HOME/.npm-global/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
npm install -g @anthropic-ai/claude-code
```

**الطريقة ج: nvm + npm (عند عدم توفر Node.js 18+)**

المصدر الافتراضي لـ Alinux 4 قد يحتوي فقط على Node.js 16، هذه الطريقة تستخدم nvm لتثبيت إصدار LTS:

```bash
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | bash
source ~/.bashrc
nvm install --lts
npm install -g @anthropic-ai/claude-code
```

أو استخدم البرنامج النصي الآلي (احتياطي تلقائي للطرق الثلاث):

```bash
bash scripts/install-claude-code.sh
```

### الخطوة 3: التحقق من التثبيت

```bash
claude --version
claude doctor
```

### الخطوة 4: تكوين مزود API تابع لجهة خارجية

إذا كان المستخدم **لا** يستخدم حساب Anthropic مباشرةً، فقم بتكوين `~/.claude/settings.json` مع مزود API الخاص به:

```bash
mkdir -p ~/.claude
```

**قالب تكوين DashScope (Qwen):**

اكتب ما يلي في `~/.claude/settings.json`:

```json
{
  "env": {
    "ANTHROPIC_BASE_URL": "https://dashscope.aliyuncs.com/api/v2/apps/claude-code-proxy",
    "ANTHROPIC_AUTH_TOKEN": "YOUR_API_KEY",
    "ANTHROPIC_MODEL": "qwen3-coder-plus",
    "ANTHROPIC_SMALL_FAST_MODEL": "qwen3-coder-plus"
  }
}
```

استبدل `YOUR_API_KEY` بمفتاح API الفعلي للمستخدم.

**بديل: متغيرات بيئة الصدفة**

إذا كان المستخدم يفضل متغيرات بيئة الصدفة على `settings.json`، أضف إلى `~/.bashrc`:

```bash
export ANTHROPIC_BASE_URL="https://dashscope.aliyuncs.com/api/v2/apps/claude-code-proxy"
export ANTHROPIC_AUTH_TOKEN="YOUR_API_KEY"
export ANTHROPIC_MODEL="qwen3-coder-plus"
export ANTHROPIC_SMALL_FAST_MODEL="qwen3-coder-plus"
```

ثم `source ~/.bashrc`.

**أمر واحد مع برنامج نصي (إدخال مفتاح تفاعلي):**

```bash
bash scripts/install-claude-code.sh --config
```

### الخطوة 5: اختبار التشغيل

```bash
claude "مرحبًا، أخبرني من أنت"
```

إذا كنت تستخدم API تابع لجهة خارجية، تحقق من استجابة النموذج بشكل صحيح. إذا رأيت أخطاء مصادقة، تحقق مرة أخرى من مفتاح API وعنوان URL الأساسي.

## استكشاف الأخطاء وإصلاحها

| العَرَض | الإصلاح |
|---------|--------|
| `command not found: claude` | تحقق من أن `~/.local/bin` في PATH: `export PATH="$HOME/.local/bin:$PATH"` |
| المثبت الأصلي يتعطل | جرب طريقة npm (الطريقة ب أو ج) |
| خطأ صلاحية `EACCES` (npm) | استخدم إصلاح بادئة npm الموضح في الطريقة ب |
| `model not found` | تحقق من أن قيمة `ANTHROPIC_MODEL` تطابق اسم نموذج المزود تمامًا |
| أخطاء انتهاء المهلة | أضف `"API_TIMEOUT_MS": "600000"` إلى كتلة env في `settings.json` |
| `GLIBC_xxx not found` | شغّل `sudo dnf update glibc libstdc++` لتحديث مكتبة C |
| تعارض قفل dnf | انتظر حتى تنتهي عملية dnf الأخرى، أو استخدم `sudo kill` للعملية العالقة |

## إلغاء التثبيت

**التثبيت الأصلي:**
```bash
rm -f ~/.local/bin/claude
rm -rf ~/.local/share/claude
```

**تثبيت npm:**
```bash
npm uninstall -g @anthropic-ai/claude-code
```

**إزالة التكوين (اختياري):**
```bash
rm -rf ~/.claude
rm -f ~/.claude.json
```
