---
name: install-hermes
description: تثبيت وتكوين وكيل Hermes من Nous Research بنقرة واحدة. يتضمن تثبيت Hermes من الصفر، إضافة مزودي LLM (OpenRouter، Anthropic، OpenAI، z.ai/GLM، Kimi، DeepSeek، Alibaba Qwen، Ollama، إلخ)، إعداد منصات المراسلة (Telegram، Discord، Slack، DingTalk، Feishu/Lark، Weixin، WeCom)، تثبيت واجهة Hermes Workspace على الويب، والترحيل من OpenClaw. استخدم عندما يطلب المستخدم تثبيت Hermes، أو إعداد مزود، أو تكوين منصة مراسلة، أو إضافة روبوت، أو أي مهمة إعداد Hermes.
lang: ar
---

# تثبيت وتكوين وكيل Hermes بنقرة واحدة
**نظام التشغيل**: Linux / macOS / WSL2 / Android (Termux). لا يدعم Windows الأصلي.

## التعرف على النية وتوجيه الإجراء

عندما يعبر المستخدم عن النوايا التالية، نفذ سير العمل المقابل:

| يقول المستخدم | سير العمل المقابل |
|----------------|-------------------|
| «تثبيت Hermes» / «من الصفر» | [سير العمل 1: تثبيت جديد](#سير-العمل-1-تثبيت-جديد) |
| «تثبيت [اسم المزود]» / «تكوين [اسم النموذج]» / «ربط [المورد]» | [سير العمل 2: إضافة مزود](#سير-العمل-2-إضافة-مزود) |
| «ربط [اسم المنصة]» / «تكوين [Telegram/DingTalk/Feishu/WeChat]» / «تثبيت روبوت» | [سير العمل 3: إضافة منصة مراسلة](#سير-العمل-3-إضافة-منصة-مراسلة) |
| «تثبيت Workspace» / «واجهة ويب» / «واجهة رسومية» | [سير العمل 4: تثبيت Hermes Workspace](#سير-العمل-4-تثبيت-hermes-workspace-web-ui) |
| «الترحيل من OpenClaw» | [سير العمل 5: الترحيل من OpenClaw](#سير-العمل-5-الترحيل-من-openclaw) |
| «فحص التكوين» / «هناك مشكلة» / «لا يعمل» | [سير العمل 6: التشخيص والإصلاح](#سير-العمل-6-التشخيص-والإصلاح) |

---

## سير العمل 1: تثبيت جديد

### الفحص المسبق

```bash
git --version   # يجب أن يكون متاحًا
```

### تنفيذ التثبيت

```bash
bash ./scripts/install.sh
source ~/.bashrc   # أو source ~/.zshrc
hermes doctor      # التحقق
```

> **شرح عملية التثبيت**:
> - البرنامج النصي يقوم بـ **تثبيت الحد الأدنى** افتراضيًا (يتخطى المكونات الثقيلة مثل daytona/playwright/WhatsApp)،速度快
> - للوظائف الكاملة (أدوات المتصفح، WhatsApp إلخ) أضف المعامل `--full`
> - البرنامج النصي **يتخطى** معالج التكوين التفاعلي افتراضيًا، بعد التثبيت شغّل `hermes setup` للتكوين
> - للتكوين المباشر أثناء التثبيت، أضف المعامل `--with-setup`
> - لسيناريوهات CI/الأتمتة، شغّل مباشرة، لن يظهر أي حظر تفاعلي

**معلمات التثبيت**:

| المعامل | الشرح |
|---------|--------|
| (بدون معامل) | تثبيت الحد الأدنى، الحزمة الأساسية فقط، الأسرع (**موصى به للمبتدئين**) |
| `--full` | تثبيت جميع الإضافات (daytona، playwright، WhatsApp إلخ) |
| `--with-setup` | بدء معالج التكوين بعد التثبيت |

### التكوين الأولي

```bash
hermes model       # اختر المزود والنموذج
hermes             # بدء أول محادثة للتحقق
```

---

## سير العمل 2: إضافة مزود

> نية المستخدم: «أريد تثبيت OpenRouter» أو «ربط DeepSeek» أو «استخدام Claude» أو «تكوين Kimi» إلخ.

### الخطوة 1: تحديد نوع المزود

تعرف على المزود الذي حدده المستخدم من جدول المراجعة السريعة التالي:

| المزود | اسم متغير البيئة | الأمر التفاعلي | مرجع التكوين التفصيلي |
|---------|-------------------|---------------|-------------------|
| Alibaba / Tongyi Qianwen | `DASHSCOPE_API_KEY` | `hermes model` | [model.md](references/model.md) |
| DeepSeek | `DEEPSEEK_API_KEY` | `hermes model` | [model.md](references/model.md) |
| z.ai / Zhipu GLM | `GLM_API_KEY` | `hermes model` | [model.md](references/model.md) |
| Kimi / Moonshot China | `KIMI_CN_API_KEY` | `hermes model` | [model.md](references/model.md) |
| MiniMax China | `MINIMAX_CN_API_KEY` | `hermes model` | [model.md](references/model.md) |
| Ollama (محلي) | لا يحتاج مفتاح | `hermes model` | [model.md](references/model.md) |

### الخطوة 2: جمع المعلومات الضرورية

اسأل المستخدم عن بيانات الاعتماد المطلوبة للمزود:

- **نوع مفتاح API**: معظم المزودين يحتاجون فقط مفتاح API واحد
- **نوع OAuth** (Nous Portal / Codex / GitHub Copilot / Anthropic / Google Gemini): ستعرض المحطة رمز مسح أو رابط متصفح، يتابع المستخدم التعليمات لإكمال التفويض
- **نموذج محلي** (Ollama): تأكد من أن Ollama قيد التشغيل وأن النموذج محمل

### الخطوة 3: تكوين بنقرة واحدة

**الطريقة الموصى بها — المعالج التفاعلي**:

```bash
hermes model
# اتبع التعليمات لاختيار المزود → لصق مفتاح API / مسح رمز التفويض → اختيار النموذج
```

**طريقة البرنامج النصي — عند معرفة مفتاح API**:

```bash
hermes config set <ENV_VAR_NAME> <api-key-value>
hermes config set model <provider>/<model-id>
```

مثال لتكوين DeepSeek:

```bash
hermes config set DEEPSEEK_API_KEY sk-xxx
hermes config set model deepseek/deepseek-chat
```

### الخطوة 4: التحقق

```bash
hermes doctor
hermes          # بدء محادثة، تأكد من عرض النموذج الصحيح في الشعار
```

> **الحد الأدنى للنموذج**: نافذة سياق 64K توكن. النماذج الأقل من 64K سيتم رفضها عند بدء التشغيل.
> **النموذج المساعد**: حتى إذا تم تكوين النموذج الرئيسي، بعض الأدوات (الرؤية، ملخص الويب) تستخدم افتراضيًا Gemini Flash على OpenRouter. يُوصى بتكوين `OPENROUTER_API_KEY` أيضًا لفتح قدرات الأدوات الكاملة.

---

## سير العمل 3: إضافة منصة مراسلة

> نية المستخدم: «ربط DingTalk» أو «تكوين روبوت Feishu» أو «روبوت WeChat» أو «روبوت Telegram» إلخ.

### الخطوة 1: تحديد المنصة

| المنصة | متطلبات بيانات الاعتماد | طريقة الاتصال | مرجع التكوين التفصيلي |
|---------|------------------------|--------------|------------------------|
| DingTalk | Client ID + Client Secret + User ID | وضع Stream (WebSocket) | [cn-messaging-platforms.md](references/cn-messaging-platforms.md) |
| Feishu / Lark | App ID + App Secret | WebSocket / Webhook | [cn-messaging-platforms.md](references/cn-messaging-platforms.md) |
| WeChat | مسح رمز QR (بدون مفتاح يدوي) | استقصاء طويل | [cn-messaging-platforms.md](references/cn-messaging-platforms.md) |
| WeCom | Bot ID + Secret (أو مسح QR) | WebSocket | [cn-messaging-platforms.md](references/cn-messaging-platforms.md) |
| Telegram | Bot Token | استقصاء HTTP طويل | `hermes gateway setup` |
| Discord | Bot Token | WebSocket Gateway | `hermes gateway setup` |
| Slack | Bot Token + Signing Secret | أحداث HTTP | `hermes gateway setup` |
| WhatsApp | لا يحتاج مفتاح (مسح QR) | جسر WhatsApp Web | `hermes gateway setup` |
| Signal | لا يحتاج مفتاح | جسر Signal | `hermes gateway setup` |

### الخطوة 2: جمع بيانات الاعتماد

**قائمة جمع بيانات اعتماد المنصات الصينية**:

| المنصة | ما يحتاج المستخدم لتوفيره | طريقة الحصول |
|---------|--------------------------|---------------|
| DingTalk | Client ID، Client Secret، معرف المستخدم المسموح به | [منصة مطوري DingTalk](https://open-dev.dingtalk.com/) |
| Feishu | App ID، App Secret | [منصة Feishu المفتوحة](https://open.feishu.cn/) |
| WeChat | لا يحتاج بيانات اعتماد، مسح QR فقط | مسح QR عبر تطبيق WeChat على الهاتف |
| WeCom | Bot ID، Secret (أو مسح QR) | لوحة إدارة WeCom |

### الخطوة 3: تكوين بنقرة واحدة

**التكوين التفاعلي (موصى به)**:

```bash
hermes gateway setup
# اختر المنصة → اتبع التعليمات لإدخال بيانات الاعتماد / مسح QR → اكتمل
```

للمنصات الصينية، يدعم المعالج التفاعلي **إنشاء تطبيق تلقائيًا بمسح QR** (Feishu، WeCom) أو **تفويض بمسح QR** (DingTalk).

**التكوين اليدوي** (عند معرفة بيانات الاعتماد):

قم بتحرير `~/.hermes/.env`، واكتب متغيرات البيئة المقابلة:

```bash
# DingTalk
DINGTALK_CLIENT_ID=your-app-key
DINGTALK_CLIENT_SECRET=your-app-secret
DINGTALK_ALLOWED_USERS=user-id-1

# Feishu
FEISHU_APP_ID=cli_xxx
FEISHU_APP_SECRET=secret_xxx
FEISHU_CONNECTION_MODE=websocket
FEISHU_ALLOWED_USERS=ou_xxx

# WeCom
WECOM_BOT_ID=your-bot-id
WECOM_SECRET=your-secret
```

### الخطوة 4: بدء التشغيل والتحقق

```bash
hermes gateway          # بدء البوابة
hermes gateway status   # فحص حالة كل منصة
```

أرسل رسالة اختبار إلى الروبوت للتحقق من الاتصال.

---

## سير العمل 4: تثبيت Hermes Workspace (واجهة ويب)

> نية المستخدم: «تثبيت واجهة رسومية» أو «واجهة ويب» أو «Workspace» أو «لوحة تحكم ويب».

Hermes Workspace هي واجهة إدارة مرئية قائمة على الويب، تدعم الدردشة، تصفح الذاكرة، إدارة المهارات، عمليات المحطة.

### المتطلبات المسبقة

- Node.js 22+ (`node --version`)
- وكيل Hermes مثبت والبوابة قابلة للوصول

### تثبيت بنقرة واحدة

```bash
git clone https://github.com/outsourc-e/hermes-workspace.git
cd hermes-workspace
pnpm install
cp .env.example .env
```

### الاتصال بـ Hermes موجود

```bash
# تحرير .env
echo 'HERMES_API_URL=http://127.0.0.1:8642' >> .env
echo 'HERMES_DASHBOARD_URL=http://127.0.0.1:9119' >> .env

# بدء التشغيل
pnpm dev    # http://localhost:3000
```

### بدء بنقرة واحدة عبر Docker (يشمل Agent + Workspace)

```bash
git clone https://github.com/outsourc-e/hermes-workspace.git
cd hermes-workspace
cp .env.example .env
# حرّر .env، أضف على الأقل مفتاح API واحد للمزود
docker compose up
# افتح http://localhost:3000
```

### التحقق

```bash
curl http://127.0.0.1:8642/health         # صحة البوابة
curl http://127.0.0.1:9119/api/status     # حالة لوحة المعلومات
```

---

## سير العمل 5: الترحيل من OpenClaw

> نية المستخدم: «الترحيل من OpenClaw» أو «استيراد بيانات OpenClaw».

### الكشف التلقائي

عند تشغيل `hermes setup` لأول مرة، إذا تم اكتشاف `~/.openclaw` فسيتم عرض الترحيل تلقائيًا.

### الترحيل اليدوي

```bash
hermes claw migrate --dry-run    # معاينة
hermes claw migrate              # تنفيذ الترحيل
```

### محتوى الترحيل

SOUL.md، الذاكرة، المهارات، القائمة البيضاء للأوامر، تكوين المنصة، مفاتيح API، موارد TTS، AGENTS.md.

---

## سير العمل 6: التشخيص والإصلاح

عندما يقول المستخدم «هناك مشكلة» أو «لا يعمل» أو «خطأ»، نفذ بالترتيب التالي:

```bash
hermes doctor          # 1. تشخيص البيئة والتكوين
hermes model           # 2. إعادة اختيار/إصلاح المزود
hermes setup           # 3. معالج الإعداد الكامل
hermes sessions list   # 4. فحص الجلسات
hermes --continue      # 5. استعادة الجلسة
hermes gateway status  # 6. فحص البوابة
```

### مراجعة سريعة للمشكلات الشائعة

| العَرَض | السبب | الإصلاح |
|---------|-------|---------|
| `hermes: command not found` | لم يتم إعادة تحميل الصدفة | `source ~/.bashrc` |
| ردود فارغة/خاطئة | خطأ في مصادقة المزود | `hermes model` لإعادة التكوين |
| تشويش في نقطة النهاية المخصصة | عنوان URL أساسي خاطئ | تحقق من نقطة النهاية بعميل مستقل |
| البوابة تعمل ولكن لا توجد رسائل | رمز الروبوت/القائمة البيضاء غير مكتمل | `hermes gateway setup` |
| `--continue` لا توجد جلسة قديمة | عدم تطابق الملف الشخصي | `hermes sessions list` للتحقق |
| خطأ Alibaba 401 | استخدام نقطة نهاية دولية | عيّن `DASHSCOPE_BASE_URL`، انظر المشكلة رقم 8 |
| `Unknown TERMINAL_ENV 'auto'` | terminal.backend غير مضبوط صراحةً | `hermes config set terminal.backend local` |
| DingTalk `Unauthorized user` | ALLOWED_USERS يحتوي على رقم الموظف بدلاً من المعرف الحقيقي | احصل على `sender_id` من سجلات البوابة، انظر المشكلة رقم 9 |

---

## مراجعة سريعة لمشاكل التثبيت

### المشكلة 1: انتهاء مهلة تثبيت تبعيات Python (تعليق pip)

**البرنامج النصي المدمج**:
- يستخدم افتراضيًا `uv pip install`
- التثبيت الافتراضي هو الحد الأدنى (بدون إضافات ثقيلة)، للوظائف الكاملة أضف `--full`:
  ```bash
  bash install.sh --full
  ```

### المشكلة 2: إعادة تثبيت Python venv (تم تحسينه مدمجًا)

البرنامج النصي يحتوي على فحص مدمج: إذا كان venv موجودًا وكان `pip check` ناجحًا، تخطى إعادة البناء والتبعيات تلقائيًا.

### انتهاء مهلة مصدر npm الافتراضي (تم تحسينه مدمجًا)

**التثبيت الافتراضي الأدنى يتخطى تبعيات Node.js تمامًا**، مشكلة انتهاء مهلة npm غير موجودة في الوضع الافتراضي.

إذا واجهت انتهاء مهلة npm عند استخدام `--full` لتثبيت أدوات المتصفح: البرنامج النصي يضبط تلقائيًا مرآة npmmirror، جميع `npm install` تستخدم `--registry=https://registry.npmmirror.com`.

إذا واجهت خطأ `ENOTEMPTY` (بقايا من تثبيت سابق)، نظف ثم أعد المحاولة:
```bash
rm -rf ~/.hermes/hermes-agent/node_modules
npm install --registry=https://registry.npmmirror.com --prefix ~/.hermes/hermes-agent
```

### المشكلة 4: انتهاء مهلة تنزيل Playwright (تم تحسينه مدمجًا)

البرنامج النصي يضبط `PLAYWRIGHT_DOWNLOAD_HOST=https://npmmirror.com/mirrors/playwright`، ويستخدم `npx --yes playwright install chromium` لتخطي التأكيد التفاعلي.

إعادة المحاولة يدويًا:
```bash
export PLAYWRIGHT_DOWNLOAD_HOST=https://npmmirror.com/mirrors/playwright
cd ~/.hermes/hermes-agent && npx --yes playwright install chromium
```

### المشكلة 5: تعليق تبعية WhatsApp Bridge GitHub (تمت إضافة مهلة مدمجة)

بعض التبعيات تسحب مباشرة من GitHub، البرنامج النصي أضاف `timeout 120`.

عند الحاجة إلى WhatsApp، انتظر حتى يصبح GitHub متاحًا ثم ثبّت يدويًا:
```bash
cd ~/.hermes/hermes-agent/scripts/whatsapp-bridge && npm install
```

### المشكلة 6: ظهور المعالج التفاعلي في نهاية التثبيت (تم تخطيه افتراضيًا)

البرنامج النصي افتراضيًا `RUN_SETUP=false`، لا يوجد حظر تفاعلي طوال العملية. عند الحاجة للمعالج، فعّله صراحةً:
```bash
bash install.sh --with-setup
```

### المشكلة 7: خطأ terminal.backend

القيمة الافتراضية `auto` في `config.yaml` تسبب خطأ `Unknown TERMINAL_ENV 'auto'`.

الإصلاح (واجب بعد التثبيت):
```bash
hermes config set terminal.backend local
```

### المشكلة 8: خطوات التكوين الكاملة لـ Tongyi Qianwen (Alibaba/DashScope)

Hermes يستدعي افتراضيًا نقطة النهاية **الدولية** `dashscope-intl.aliyuncs.com`، مفاتيح المنطقة الصينية ستظهر 401. ويجب ضبط المزود صراحةً على `alibaba` (ليس `custom`)، ويجب كتابة مفتاح API في `.env` وليس `config.yaml`.

**الخطوة 1: أضف في `~/.hermes/.env`**:
```bash
DASHSCOPE_API_KEY=...
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
```

**الخطوة 2: عيّن في `~/.hermes/config.yaml`**:
```yaml
model:
  provider: "alibaba"
  default: "qwen-plus"  # qwen-max لديه فقط 32K سياق، لا يفي بالحد الأدنى 64K لـ Hermes!
                        # qwen-plus / qwen-turbo / qwen-long لديهم 131K+ سياق، يمكن استخدامها بشكل طبيعي
```

**الخطوة 3: التحقق**:
```bash
hermes doctor   # يجب أن يظهر ✓ Alibaba/DashScope
hermes          # بدء محادثة للتحقق
```

> **الأخطاء الشائعة**:
> - استخدام `provider: custom` سيظهر "not a recognised provider" (على الرغم من أن doctor لا يظهر خطأ، لكن السلوك غير طبيعي)
> - كتابة `api_key` في كتلة `model:` في `config.yaml` غير فعال، يجب استخدام متغير البيئة `DASHSCOPE_API_KEY`
> - **`qwen-max` غير متاح**: نافذة السياق فقط 32K، أقل من الحد الأدنى 64K لـ Hermes، سيظهر خطأ عند بدء التشغيل
> - يُوصى باستخدام `qwen-plus` (131K) أو `qwen-turbo` (131K) أو `qwen-long` (10M)

### المشكلة 9: رقم الموظف في ALLOWED_USERS في DingTalk غير صالح

`DINGTALK_ALLOWED_USERS` يحتاج **معرف المستخدم** داخل نظام DingTalk (تنسيق مثل `$:LWCP_v1:$xxxx`)، وهو يختلف عن رقم الموظف.

**طريقة الحصول**:
1. لا تضبط `DINGTALK_ALLOWED_USERS` مؤقتًا، ابدأ البوابة
2. أرسل رسالة إلى الروبوت من DingTalk
3. ابحث في السجلات عن:
   ```
   WARNING gateway.run: Unauthorized user: $:LWCP_v1:$MJqzUSC2... (الاسم) on dingtalk
   ```
4. املأ هذا المعرف في `~/.hermes/.env`:
   ```bash
   DINGTALK_ALLOWED_USERS=$:LWCP_v1:$MJqzUSC2TvsmFU4Pp/Q2osUNJaBYAh1P
   ```
5. أعد تشغيل البوابة: `hermes gateway stop && hermes gateway run &`

---

## مراجعة سريعة لملفات التكوين

| الملف | الاستخدام | المحتوى النموذجي |
|-------|-----------|------------------|
| `~/.hermes/.env` | المفاتيح والرموز | مفتاح API، رمز الروبوت |
| `~/.hermes/config.yaml` | تكوين غير المفاتيح | النموذج، النهاية الخلفية للمحطة، إعدادات المنصة |
| `~/.hermes/auth.json` | بيانات اعتماد OAuth | تجديد token تلقائيًا |

### أوامر CLI الشائعة

| الأمر | الشرح |
|-------|--------|
| `hermes` | بدء محادثة |
| `hermes --tui` | واجهة TUI حديثة |
| `hermes model` | اختيار/تكوين المزود |
| `hermes setup` | معالج الإعداد الكامل |
| `hermes doctor` | تشخيص المشكلات |
| `hermes update` | التحديث إلى أحدث إصدار |
| `hermes gateway` | إدارة بوابة الرسائل |
| `hermes config set` | تعيين عنصر تكوين |
| `hermes tools` | تكوين الأدوات |
| `hermes skills` | تصفح/تثبيت المهارات |
| `hermes claw migrate` | الترحيل من OpenClaw |

---

## الوثائق المرجعية

- **تكوين المزود التفصيلي** (يشمل النماذج المحلية z.ai/GLM، Kimi، DeepSeek، Alibaba Qwen، MiniMax والمزودين الدوليين): [references/model.md](references/model.md)
- **ربط منصات المراسلة الصينية** (وضع Stream في DingTalk، WebSocket/Webhook في Feishu، WeChat iLink Bot، WeCom AI Bot): [references/cn-messaging-platforms.md](references/cn-messaging-platforms.md)
- **المرجع العام للتكوين** (النهاية الخلفية للمحطة، MCP، المهارات، الصوت إلخ): [references/quickstart-reference.md](references/quickstart-reference.md)
- **الوثائق الرسمية**: https://hermes-agent.nousresearch.com/docs
- **GitHub**: https://github.com/NousResearch/hermes-agent
