---
name: storage-resize
version: 1.0.0
description: مهارة توسيع قرص Linux (نظام إدارة الحزم RPM)، تنفذ تعديل القسم وتوسيع نظام الملفات تلقائيًا بعد توسيع القرص السحابي. تدعم التوسيع عبر الإنترنت للقرص النظامي/قرص البيانات، متوافقة مع أنظمة الملفات XFS/EXT4/Btrfs. مناسبة لأنظمة Linux التي تستخدم إدارة الحزم RPM (مثل Alibaba Cloud Linux).
layer: system
lifecycle: operations
dependencies:
  - aliyun-ecs
lang: ar
---

# توسيع التخزين - توسيع القرص

## الموقع الأساسي

**عملية توسيع القرص على مرحلتين:**
1. **مرحلة المنصة السحابية**: استخدم مهارة `aliyun-ecs` لإكمال توسيع القرص السحابي
2. **مرحلة نظام التشغيل**: تنفيذ تعديل القسم وتوسيع نظام الملفات

**القيود الهامة:**
- ☁️ أقراص Alibaba Cloud **تدعم التوسيع فقط، لا تدعم التصغير**
- 📀 تدعم سيناريوهين: **القرص النظامي** و **قرص البيانات**
- ⚡ **التوسيع عبر الإنترنت**: بعد توسيع القرص السحابي، لا حاجة لإعادة تشغيل المثيل، إعادة المسح عبر NVMe كافية (أجهزة NVMe)

---

## المتطلبات المسبقة

### 1. المهارات المعتمدة

تعتمد هذه المهارة على مهارة `aliyun-ecs` لعمليات المنصة السحابية:
- الاستعلام عن معلومات القرص (`DescribeDisks`)
- تنفيذ توسيع القرص (`ResizeDisk`)
- الاستعلام عن معلومات المثيل (`DescribeInstances`)

### 2. تثبيت الأدوات

```bash
# التحقق من الأدوات الضرورية وتثبيتها
yum install -y cloud-utils-growpart xfsprogs e2fsprogs btrfs-progs

# التحقق من تثبيت الأدوات
which growpart xfs_growfs resize2fs
```

### 3. متطلبات الصلاحيات

- **مصادقة Alibaba Cloud CLI**: يحتاج تكوين `aliyun configure` (يفضل استخدام EcsRamRole)
- **صلاحيات النظام**: يحتاج صلاحيات root لتنفيذ عمليات القسم ونظام الملفات

---

## بداية سريعة

### عملية التوسيع بنقرة واحدة

```bash
# 1. تأكيد اسم الجهاز ونوع نظام الملفات
lsblk -f /dev/nvme0n1

# 2. توسيع المنصة السحابية (استخدام مهارة aliyun-ecs)
# aliyun ecs ResizeDisk --DiskId <disk-id> --NewSize <new-size> --RegionId <region>

# 3. إعادة مسح جهاز NVMe (جعل OS يتعرف على السعة الجديدة)
echo 1 > /sys/block/nvme0n1/device/rescan_controller

# 4. تأكيد التعرف على السعة الجديدة
lsblk /dev/nvme0n1

# 5. توسيع القسم
growpart /dev/nvme0n1 3

# 6. توسيع نظام الملفات (اختر الأمر حسب النوع)
xfs_growfs /          # XFS (استخدم نقطة التحميل)
resize2fs /dev/nvme0n1p3   # EXT4 (استخدم مسار الجهاز)

# 7. التحقق
df -h /
```

---

## أنظمة الملفات المدعومة

| نظام الملفات | أمر التوسيع | نوع المعامل | ملاحظات |
|-------------|-----------|-----------|--------|
| XFS | `xfs_growfs /mountpoint` | نقطة التحميل | نظام الملفات الافتراضي لـ Alinux4 |
| EXT4 | `resize2fs /dev/vdb1` | مسار الجهاز | يدعم التوسيع عبر الإنترنت |
| Btrfs | `btrfs filesystem resize max /mountpoint` | نقطة التحميل | يحتاج btrfs-progs |

### كشف نوع نظام الملفات

```bash
# الطريقة 1: استخدام df
df -T /

# الطريقة 2: استخدام lsblk
lsblk -f /dev/nvme0n1p3

# الطريقة 3: استخدام mount
mount | grep "on / "
```

---

## العملية الكاملة

### الخطوة 1: توسيع المنصة السحابية (استخدام مهارة aliyun-ecs)

```bash
# الحصول على معرف المثيل والمنطقة (داخل مثيل ECS)
INSTANCE_ID=$(curl -s http://100.100.100.200/latest/meta-data/instance-id)
REGION_ID=$(curl -s http://100.100.100.200/latest/meta-data/region-id)

# الاستعلام عن معلومات القرص النظامي
aliyun ecs DescribeDisks \
  --RegionId $REGION_ID \
  --InstanceId $INSTANCE_ID \
  --DiskType system

# تنفيذ التوسيع (مثال: 40GB → 90GB)
aliyun ecs ResizeDisk \
  --DiskId d-bp1234567890abcdef \
  --NewSize 90 \
  --RegionId $REGION_ID
```

### الخطوة 2: التوسيع داخل نظام التشغيل

```bash
# 2.1 التعرف على نوع الجهاز
lsblk

# 2.2 إعادة مسح جهاز NVMe (خطوة حاسمة!)
# بعد توسيع القرص السحابي، تحتاج أجهزة NVMe إلى إعادة مسح وحدة التحكم للتعرف على السعة الجديدة
echo 1 > /sys/block/nvme0n1/device/rescan_controller

# 2.3 التحقق من التعرف على السعة الجديدة
lsblk /dev/nvme0n1

# 2.4 توسيع القسم
growpart /dev/nvme0n1 3

# 2.5 توسيع نظام الملفات
# تأكد أولاً من نوع نظام الملفات
FS_TYPE=$(df -T / | tail -1 | awk '{print $2}')

if [ "$FS_TYPE" = "xfs" ]; then
    xfs_growfs /
elif [ "$FS_TYPE" = "ext4" ]; then
    resize2fs /dev/nvme0n1p3
elif [ "$FS_TYPE" = "btrfs" ]; then
    btrfs filesystem resize max /
fi

# 2.6 التحقق من النتيجة
df -h /
lsblk /dev/nvme0n1
```

---

## التعرف على نوع الجهاز

| نوع الجهاز | مثال | طريقة إعادة المسح |
|-----------|------|-----------------|
| NVMe | `/dev/nvme0n1` | `echo 1 > /sys/block/nvme0n1/device/rescan_controller` |
| VirtIO | `/dev/vda` | `blockdev --rereadpt /dev/vda` |
| SATA | `/dev/sda` | `blockdev --rereadpt /dev/sda` |

### برنامج التعرف التلقائي

```bash
DEVICE="/dev/nvme0n1"

if [[ "$DEVICE" == /dev/nvme* ]]; then
    # جهاز NVMe
    echo 1 > /sys/block/$(basename $DEVICE)/device/rescan_controller
elif [[ "$DEVICE" == /dev/vd* ]] || [[ "$DEVICE" == /dev/sd* ]]; then
    # جهاز VirtIO أو SATA
    blockdev --rereadpt $DEVICE
fi
```

---

## استكشاف الأخطاء وإصلاحها

### المشكلة 1: أمر growpart غير موجود

```bash
# تثبيت حزمة الأدوات
yum install -y cloud-utils-growpart
```

### المشكلة 2: OS لم يتعرف على السعة الجديدة بعد توسيع القرص السحابي

```bash
# جهاز NVMe: إعادة مسح وحدة التحكم
echo 1 > /sys/block/nvme0n1/device/rescan_controller

# التحقق
lsblk /dev/nvme0n1
```

### المشكلة 3: خطأ xfs_growfs "not mounted"

```bash
# XFS يجب استخدام نقطة التحميل، لا يمكن استخدام مسار الجهاز
xfs_growfs /data        # ✓ صحيح
xfs_growfs /dev/vdb1    # ✗ خطأ

# تأكيد نقطة التحميل
mount | grep vdb
```

### المشكلة 4: خطأ resize2fs "Device busy"

```bash
# EXT4 يدعم التوسيع عبر الإنترنت، تأكد من أن الجهاز محمل
# إذا لم يكن محملًا، قم بتحميله أولاً ثم وسّع
mount /dev/vdb1 /data
resize2fs /dev/vdb1
```

### المشكلة 5: السعة لم تتغير بعد التوسيع

```bash
# التحقق خطوة بخطوة
lsblk /dev/nvme0n1      # تحقق من سعة القرص (يجب أن تظهر السعة الجديدة)
lsblk /dev/nvme0n1p3    # تحقق من سعة القسم (يجب أن تظهر السعة الجديدة)
df -h /                 # تحقق من سعة نظام الملفات (يجب أن تظهر السعة الجديدة)

# بناءً على النتائج، حدد مكان المشكلة
```

### المشكلة 6: خطأ blockdev --rereadpt "Device or resource busy"

```bash
# هذه ظاهرة طبيعية، عندما يكون الجهاز محملًا لا يمكن إعادة قراءة جدول الأقسام
# أجهزة NVMe تستخدم طريقة rescan_controller
echo 1 > /sys/block/nvme0n1/device/rescan_controller

# إذا لم ينجح، قد يحتاج إعادة تشغيل المثيل
```

---

## أفضل الممارسات

### 1. النسخ الاحتياطي قبل التوسيع

```bash
# إنشاء نسخة احتياطية بلقطة
aliyun ecs CreateSnapshot \
  --DiskId d-bp1234567890abcdef \
  --SnapshotName "pre-resize-backup-$(date +%Y%m%d)"
```

### 2. عملية التوسيع عبر الإنترنت

```bash
# 1. توسيع المنصة السحابية
aliyun ecs ResizeDisk --DiskId <disk-id> --NewSize <new-size> --RegionId <region>

# 2. انتظار تفعيل المنصة السحابية
sleep 10

# 3. التحقق من اكتمال توسيع المنصة السحابية
aliyun ecs DescribeDisks --RegionId <region> --DiskIds "[\"<disk-id>\"]"

# 4. إعادة المسح داخل OS
echo 1 > /sys/block/nvme0n1/device/rescan_controller

# 5. توسيع القسم ونظام الملفات
growpart /dev/nvme0n1 3
resize2fs /dev/nvme0n1p3  # أو xfs_growfs /
```

### 3. برنامج الأتمتة

```bash
#!/bin/bash
# auto-expand-disk.sh

set -e

DEVICE=$1
PARTITION=$2
NEW_SIZE=$3

# الكشف التلقائي عن نوع نظام الملفات
FS_TYPE=$(lsblk -f /dev/${DEVICE}${PARTITION} --noheadings --output FSTYPE | tr -d ' ')

# توسيع القسم
growpart /dev/$DEVICE $PARTITION

# توسيع نظام الملفات
if [ "$FS_TYPE" = "xfs" ]; then
    MOUNTPOINT=$(df /dev/${DEVICE}${PARTITION} | tail -1 | awk '{print $6}')
    xfs_growfs $MOUNTPOINT
elif [ "$FS_TYPE" = "ext4" ]; then
    resize2fs /dev/${DEVICE}${PARTITION}
fi

echo "✅ اكتمل التوسيع!"
df -h /
```

---

## الموارد الإضافية

- **أمثلة تفصيلية**: راجع [examples.md](examples.md)
- **مرجع تقني**: راجع [reference.md](reference.md)
- **المهارات المعتمدة**: [aliyun-ecs](../aliyun-ecs/SKILL.md)

---

**الإصدار المطبق**: Alinux4  
**آخر تحديث**: 2026-03-19  
**المهارات المعتمدة**: aliyun-ecs
