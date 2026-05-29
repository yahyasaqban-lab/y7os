---
name: kernel-dev
version: 1.0.0
description: مهارة أتمتة تطوير نواة Linux (نظام إدارة الحزم RPM)، توفر تجميع النواة (طريقتا SRPM/Upstream)، إعداد بيئة تطوير وحدات النواة، تثبيت التبعيات، إنشاء كود أمثلة وغيرها. نواة Linux الرسمية وأحدث النواة من المنبع، متوافقة مع كل من x86_64 و aarch64. سيناريوهات الاستخدام: تطوير نواة مخصصة، تطوير وحدات التشغيل، التحقق من إصلاح ثغرات النواة. مناسبة لأنظمة Linux التي تستخدم إدارة الحزم RPM (مثل Alibaba Cloud Linux).
layer: core
lifecycle: production
lang: ar
---

# تطوير النواة - أتمتة تطوير نواة Linux

## الموقع الأساسي

**خمس وظائف رئيسية:**
1. **كشف التبعيات وتثبيتها** - كشف وتثبيت الحزم البرمجية اللازمة لتطوير النواة تلقائيًا
2. **تثبيت سلسلة الأدوات** - تثبيت المترجم (gcc)، make، git وأدوات التطوير الأخرى
3. **تثبيت حزمة devel للنواة** - تنزيل وتثبيت حزمة devel لنواة النظام الحالية
4. **تجميع النواة** - يدعم طريقتين للتجميع:
   - **طريقة SRPM**: نواة Alinux4 الرسمية، تنتج حزم RPM، مناسبة لبيئات الإنتاج
   - **طريقة Upstream**: أحدث نواة من kernel.org، تجميع سريع، مناسب لاختبار الميزات الجديدة
5. **تجميع واختبار الوحدات** - اختبار تجميع وحدة نواة نموذجية

**البنى المدعومة:**
- `x86_64` — خوادم Intel/AMD 64 بت
- `aarch64` — خوادم ARM 64 بت (مثل Yitian 710)

**القيود الهامة:**
- 🔒 يتطلب صلاحيات الجذر لتنفيذ عمليات النواة
- 📦 نظام Linux فقط
- ⚠️ تجميع النواة يستهلك موارد نظام كبيرة (يُوصى بذاكرة 4 جيجابايت على الأقل)
- ⏱️ وقت التجميع: طريقة SRPM من 1-3 ساعات، طريقة Upstream من 30-60 دقيقة

---

## بداية سريعة

### إعداد بيئة التطوير بنقرة واحدة

```bash
# 1. كشف بنية النظام
ARCH=$(uname -m)
KERNEL_VER=$(uname -r)
echo "البنية: $ARCH | النواة: $KERNEL_VER"
# x86_64 مثال: البنية: x86_64 | النواة: 6.6.102-5.2.alnx4.x86_64
# aarch64 مثال: البنية: aarch64 | النواة: 6.6.102-5.2.alnx4.aarch64

# 2. التحقق من نظام Alinux4
grep -i 'alinux\\|alnx' /etc/os-release || echo "[تحذير] ليس نظام Alinux4"

# 3. تثبيت جميع التبعيات (عام للبنيتين)
sudo yum install -y \
  gcc gcc-c++ make binutils \
  flex bison \
  libelf-devel openssl-devel ncurses-devel \
  pahole perl python3 python3-devel \
  git ccache dwarves wget curl kmod \
  rpm-build rpmdevtools

# 4. تثبيت حزمة devel للنواة (yum يطابق البنية تلقائيًا)
sudo yum install -y kernel-devel-$KERNEL_VER kernel-headers-$KERNEL_VER

# 5. التحقق من البيئة
ls -l /lib/modules/$KERNEL_VER/build
gcc --version

# 6. تجميع النواة (اختياري، طريقتان)
# الطريقة أ: طريقة Upstream (موصى بها، سريعة)
sudo ./scripts/build-kernel.sh upstream latest 8 defconfig

# الطريقة ب: طريقة SRPM (Alinux4 الرسمية)
sudo ./scripts/build-kernel.sh srpm 6.6.102-5.2.alnx4.x86_64
```

### إنشاء أول وحدة نواة

```bash
MODULE_NAME="hello_module"
mkdir -p $MODULE_NAME && cd $MODULE_NAME

# إنشاء كود الوحدة
cat > ${MODULE_NAME}.c << 'EOF'
#include <linux/init.h>
#include <linux/module.h>
#include <linux/kernel.h>

MODULE_LICENSE("GPL");
MODULE_AUTHOR("Alinux4 Kernel Dev");
MODULE_DESCRIPTION("Hello World kernel module for alnx4");
MODULE_VERSION("0.1");

static int __init hello_init(void)
{
    printk(KERN_INFO "hello_module: Module loaded (alnx4)\\n");
    return 0;
}

static void __exit hello_exit(void)
{
    printk(KERN_INFO "hello_module: Module unloaded\\n");
}

module_init(hello_init);
module_exit(hello_exit);
EOF

# إنشاء Makefile
cat > Makefile << 'EOF'
obj-m += hello_module.o

KERNEL_DIR := /lib/modules/$(shell uname -r)/build
PWD := $(shell pwd)

all:
\tmake -C $(KERNEL_DIR) M=$(PWD) modules

clean:
\tmake -C $(KERNEL_DIR) M=$(PWD) clean

install:
\tsudo insmod hello_module.ko

unload:
\tsudo rmmod hello_module

.PHONY: all clean install unload
EOF

# تجميع وتحميل
make
sudo make install

# عرض السجلات
dmesg | tail

# إلغاء التحميل
sudo make unload
```

---

## إعداد البيئة خطوة بخطوة

### الخطوة 1: كشف بنية النظام ومعلوماته

```bash
# كشف البنية وتعيين المتغيرات المتعلقة بالبنية
ARCH=$(uname -m)
KERNEL_VER=$(uname -r)

echo "بنية النظام: $ARCH"
echo "إصدار النواة: $KERNEL_VER"
# x86_64 نموذج: 6.6.102-5.2.alnx4.x86_64
# aarch64 نموذج: 6.6.102-5.2.alnx4.aarch64

# عرض إصدار نظام التشغيل
cat /etc/os-release

# التحقق من نظام Alinux4
grep -i 'alinux\\|alnx' /etc/os-release

# تأكيد دعم البنية
case "$ARCH" in
    x86_64)  echo "[✓] بنية x86_64، مدعومة" ;;
    aarch64) echo "[✓] بنية aarch64، مدعومة" ;;
    *)       echo "[✗] بنية غير مدعومة: $ARCH" ; exit 1 ;;
esac
```

### الخطوة 2: تثبيت تبعيات تطوير النواة

الحزم التالية عامة لـ x86_64 و aarch64، yum سيطابق البنية تلقائيًا وينزل الحزمة المناسبة:

```bash
# التبعيات العامة (مناسبة للبنيتين)
sudo yum install -y \
  gcc gcc-c++ make binutils \
  flex bison \
  libelf-devel openssl-devel ncurses-devel \
  pahole perl python3 python3-devel \
  git ccache dwarves wget curl kmod
```

**شرح الحزم:**

| الحزمة | الاستخدام | إلزامي | البنية |
|--------|-----------|--------|--------|
| gcc, gcc-c++ | مترجم GNU | ✓ | عام |
| make | أداة بناء | ✓ | عام |
| binutils | أدوات ثنائية | ✓ | عام |
| flex, bison | محلل معجمي/نحوي | ✓ | عام |
| libelf-devel | معالجة ملفات ELF | ✓ | عام |
| openssl-devel | مكتبة SSL/TLS | ✓ | عام |
| ncurses-devel | مكتبة واجهة المحطة | ✓ | عام |
| pahole | أداة تصحيح DWARF | ✓ | عام |
| kmod | أدوات وحدات النواة | ✓ | عام |
| git | التحكم في الإصدارات | ○ | عام |
| ccache | تسريع التجميع | ○ | عام |

> **ملاحظة**: مسار البنية في baseurl لمستودع yum مختلف:
> - x86_64: `https://mirrors.aliyun.com/alinux/4/updates/x86_64/os/`
> - aarch64: `https://mirrors.aliyun.com/alinux/4/updates/aarch64/os/`

**التحقق من تثبيت التبعيات:**

```bash
echo "البنية الحالية: $(uname -m)"
for pkg in gcc make flex bison libelf-devel openssl-devel ncurses-devel pahole perl python3 kmod; do
    if rpm -q $pkg &>/dev/null; then
        echo "[✓] $pkg مثبت"
    else
        echo "[✗] $pkg غير مثبت"
    fi
done
```

### الخطوة 3: تثبيت حزمة devel للنواة

```bash
# الحصول على إصدار النواة الحالية والبنية
KERNEL_VER=$(uname -r)
ARCH=$(uname -m)
echo "النواة الحالية: $KERNEL_VER (البنية: $ARCH)"
# x86_64 مثال: 6.6.102-5.2.alnx4.x86_64
# aarch64 مثال: 6.6.102-5.2.alnx4.aarch64

# تثبيت حزمة devel و headers المطابقة (yum يطابق البنية تلقائيًا)
sudo yum install -y kernel-devel-$KERNEL_VER kernel-headers-$KERNEL_VER

# التحقق من التثبيت
ls -l /lib/modules/$KERNEL_VER/build
```

**علامات نجاح التحقق:**
```
# x86_64:
/lib/modules/6.6.102-5.2.alnx4.x86_64/build -> ../../usr/src/kernels/...
# aarch64:
/lib/modules/6.6.102-5.2.alnx4.aarch64/build -> ../../usr/src/kernels/...
```

### الخطوة 4: التحقق من بيئة التجميع

```bash
# التحقق من إصدار GCC
gcc --version

# التحقق من إصدار Make
make --version

# التحقق من إصدار kmod
kmod --version

# التحقق من ملفات رأس النواة
ls /usr/include/linux/*.h | head -5

# اختبار تجميع وحدة بسيطة
mkdir -p /tmp/kernel_test && cd /tmp/kernel_test

cat > test_module.c << 'EOF'
#include <linux/init.h>
#include <linux/module.h>
MODULE_LICENSE("GPL");
static int __init test_init(void) { return 0; }
static void __exit test_exit(void) {}
module_init(test_init);
module_exit(test_exit);
EOF

cat > Makefile << 'EOF'
obj-m += test_module.o
KERNEL_DIR := /lib/modules/$(shell uname -r)/build
PWD := $(shell pwd)
all:
\tmake -C $(KERNEL_DIR) M=$(PWD) modules
clean:
\tmake -C $(KERNEL_DIR) M=$(PWD) clean
EOF

make && ls -lh test_module.ko
```

---

## تطوير وحدات النواة

### إنشاء وحدة مخصصة

البرنامج النصي التالي يمكنه إنشاء مشروع وحدة نواة كامل، بما في ذلك الكود المصدري و Makefile:

```bash
#!/bin/bash
# الاستخدام: bash create_module.sh <اسم_الوحدة>
MODULE_NAME="${1:?يرجى توفير اسم الوحدة}"

if [ -d "$MODULE_NAME" ]; then
    echo "[✗] الدليل موجود بالفعل: $MODULE_NAME"
    exit 1
fi

mkdir -p "$MODULE_NAME" && cd "$MODULE_NAME"

# إنشاء كود الوحدة
cat > ${MODULE_NAME}.c << CEOF
/* ${MODULE_NAME} - وحدة نواة لـ Alinux4 */
#include <linux/init.h>
#include <linux/module.h>
#include <linux/kernel.h>

MODULE_LICENSE("GPL");
MODULE_AUTHOR("Alinux4 Kernel Dev");
MODULE_DESCRIPTION("${MODULE_NAME}: وحدة نواة بسيطة لـ alnx4");
MODULE_VERSION("0.1");

static int __init ${MODULE_NAME}_init(void)
{
    printk(KERN_INFO "${MODULE_NAME}: تم تحميل الوحدة (alnx4)\\n");
    printk(KERN_INFO "${MODULE_NAME}: مرحباً، نواة Alinux4!\\n");
    return 0;
}

static void __exit ${MODULE_NAME}_exit(void)
{
    printk(KERN_INFO "${MODULE_NAME}: تم إلغاء تحميل الوحدة\\n");
}

module_init(${MODULE_NAME}_init);
module_exit(${MODULE_NAME}_exit);
CEOF

# إنشاء Makefile
cat > Makefile << MEOF
obj-m += \${MODULE_NAME}.o

KERNEL_DIR := /lib/modules/\\\$(shell uname -r)/build
PWD := \\\$(shell pwd)

all:
\tmake -C \\\$(KERNEL_DIR) M=\\\$(PWD) modules

clean:
\tmake -C \\\$(KERNEL_DIR) M=\\\$(PWD) clean

install:
\tsudo insmod \${MODULE_NAME}.ko

unload:
\tsudo rmmod \${MODULE_NAME}

status:
\tdmesg | tail -20 | grep \${MODULE_NAME}

.PHONY: all clean install unload status
MEOF

echo "[✓] تم إنشاء ملفات الوحدة:"
echo "  - \${MODULE_NAME}/\${MODULE_NAME}.c"
echo "  - \${MODULE_NAME}/Makefile"
echo ""
echo "بداية سريعة:"
echo "  cd \${MODULE_NAME} && make && sudo make install"
```

### تجميع واختبار الوحدة

```bash
cd my_module

# تجميع
make

# عرض الملفات المنشأة
ls -lh *.ko

# عرض معلومات الوحدة
modinfo my_module.ko

# تحميل الوحدة (يحتاج root)
sudo insmod my_module.ko

# التحقق من نجاح التحميل
lsmod | grep my_module

# عرض سجلات النواة
dmesg | tail -10

# إلغاء تحميل الوحدة
sudo rmmod my_module

# عرض السجلات مرة أخرى
dmesg | tail -10
```

---

## استكشاف الأخطاء وإصلاحها

### أدوات التشخيص الآلي

**استخدام برنامج فحص البيئة:**

```bash
# فحص جميع التبعيات
./scripts/check-env.sh

# تثبيت التبعيات المفقودة تلقائيًا
sudo ./scripts/install-deps.sh

# إعداد البيئة بنقرة واحدة
sudo ./scripts/setup.sh
```

### الأسئلة الشائعة

**س1: ملفات رأس النواة مفقودة**

```bash
# التحقق من حزمة devel
rpm -qa | grep kernel-devel

# تثبيت حزمة devel المطابقة
sudo yum install kernel-devel-$(uname -r) kernel-headers-$(uname -r)

# التحقق من الرابط
ls -l /lib/modules/$(uname -r)/build
```

**س2: عدم تطابق إصدار GCC**

```bash
# عرض إصدار GCC
gcc --version

# إعادة تثبيت GCC
sudo yum reinstall gcc gcc-c++
```

**س3: ذاكرة غير كافية أثناء التجميع**

```bash
# تقليل عدد خيوط التجميع
make -j2

# أو زيادة swap
sudo fallocate -l 4G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

**س4: فشل insmod - تنسيق غير صالح**

```bash
# التحقق من تطابق إصدار النواة
uname -r
modinfo my_module.ko | grep vermagic

# إذا لم يتطابق، أعد التجميع
make clean && make
```

**س5: Secure Boot يمنع تحميل الوحدة**

```bash
# تعطيل Secure Boot مؤقتًا (اضغط F2/Del أثناء إعادة التشغيل للدخول إلى BIOS)
# أو توقيع الوحدة
sudo mokutil --disable-validation
```

**س6: أداة kmod مفقودة**

```bash
# تثبيت kmod
sudo yum install kmod

# التحقق
kmod --version
```

**س7: تحذير تجميع "compiler differs from the one used to build the kernel"**

هذا تحذير طبيعي، يعني أن إصدار GCC الحالي يختلف قليلاً عن إصدار GCC الذي تم تجميع النواة به.
طالما أن الإصدار الرئيسي متطابق (كلاهما GCC 12.3 مثلاً)، يمكن تجاهله بأمان.

```bash
# عرض إصدار تجميع النواة
cat /proc/version

# عرض إصدار GCC الحالي
gcc --version
```

**س8: تم تخطي إنشاء BTF**

```bash
# رسالة تحذير: Skipping BTF generation due to unavailability of vmlinux
# هذا طبيعي، BTF وظيفة اختيارية لا تؤثر على الوظائف الأساسية للوحدة
# لدعم BTF، يلزم تجميع النواة كاملة
```

### أوامر التشخيص
