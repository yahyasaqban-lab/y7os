---
name: github
version: 1.0.0
description: "التفاعل مع GitHub باستخدام واجهة سطر الأوامر `gh`. استخدم `gh issue` و `gh pr` و `gh run` و `gh api` للقضايا وطلبات السحب وتشغيلات CI والاستعلامات المتقدمة."
layer: application
lifecycle: usage
lang: ar
---
# مهارة GitHub

استخدم واجهة سطر الأوامر `gh` للتفاعل مع GitHub. حدد دائماً `--repo owner/repo` عندما لا تكون في دليل git، أو استخدم عناوين URL مباشرة.

## التثبيت

في Alinux4، استخدم الأمر التالي:

```bash
# 1. استيراد المستودع الرسمي لـ GitHub CLI
curl -o /etc/yum.repos.d/gh-cli.repo https://cli.github.com/packages/rpm/gh-cli.repo

# 2. تثبيت gh (قد يحتاج صلاحيات sudo)
dnf install gh -y

# 3. التحقق من التثبيت
gh --version
```

## طلبات السحب (Pull Requests)

التحقق من حالة CI على PR:

```bash
gh pr checks 55 --repo owner/repo
```

عرض تشغيلات سير العمل الأخيرة:

```bash
gh run list --repo owner/repo --limit 10
```

عرض تشغيل ومعرفة الخطوات التي فشلت:

```bash
gh run view <run-id> --repo owner/repo
```

عرض سجلات الخطوات الفاشلة فقط:

```bash
gh run view <run-id> --repo owner/repo --log-failed
```

## API للاستعلامات المتقدمة

أمر `gh api` مفيد للوصول إلى البيانات غير المتاحة عبر الأوامر الفرعية الأخرى.

الحصول على PR مع حقول محددة:

```bash
gh api repos/owner/repo/pulls/55 --jq '.title, .state, .user.login'
```

## إخراج JSON

معظم الأوامر تدعم `--json` للإخراج المنظم. يمكنك استخدام `--jq` للتصفية:

```bash
gh issue list --repo owner/repo --json number,title --jq '.[] | "\\(.number): \\(.title)"'
```
