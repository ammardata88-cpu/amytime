# Amy Time — نظام الحضور والانصراف لـ Frappe / ERPNext

**Amy Time** تطبيق Frappe لإدارة الحضور والانصراف بالبصمة (الوجه + GPS + الجهاز) من خلال بوابة موبايل (PWA) للموظفين، ولوحة تحكم كاملة للموارد البشرية داخل Desk.
يدعم **Frappe / ERPNext v15 و v16**.

*Amy Time is a Frappe app for attendance & check-in/out with face match, GPS geofencing and device binding. Employees use a mobile-first PWA (Arabic-first RTL, English toggle); HR works from Desk. Supports Frappe/ERPNext v15 and v16.*

---

## المميزات / Features

- **بصمة آمنة**: مطابقة وجه (face-api.js في المتصفح، والمقارنة على السيرفر)، التحقق من الموقع (haversine + حد دقة GPS)، وربط الموظف بجهاز واحد.
- **المواقع والمجموعات**: أكثر من موقع لكل مجموعة، نطاق سماح لكل موقع، أو «من أي مكان».
- **بصمة خارج النطاق**: تتحول لـ Pending بسبب مكتوب، أو تُرفض وتُسجَّل في *Amy Rejected Punch* ليراجعها HR (قبول/تجاهل).
- **الورديات**: خطة أسبوعية، ورديات ليلية (overnight)، فترات سماح، وتغيير مواعيد مؤقت (*Amy Time Change*).
- **محرك الحضور**: Present / Late / Incomplete / Absent / Off Day / On Leave، مع احتساب الأذونات والإجازات والعمل الإضافي.
- **الطلبات**: إجازة، إذن، عمل إضافي، نسيان حضور/انصراف، تبرير — كلها بدورة اعتماد وإشعارات للموظف.
- **تسجيل الموظفين**: كود تفعيل 6 أرقام، طلب تسجيل جهاز جديد، فحص تكرار الوجه بين الموظفين.
- **أمان**: توكن جهاز (يُخزَّن SHA-256 فقط)، كلمات مرور pbkdf2 (240k)، قفل بعد محاولات فاشلة، rate-limit على نقاط الدخول.
- **تقارير**: Amy Daily Attendance و Amy Attendance Summary.
- **تكامل اختياري** مع HRMS: مزامنة البصمات المعتمدة إلى `Employee Checkin`.
- **جدولة**: إعادة بناء سجل اليوم كل 30 دقيقة، وإقفال أمس بعد منتصف الليل.
- ترجمة عربية كاملة للواجهة (`translations/ar.csv`).

## التثبيت / Install

```bash
cd ~/frappe-bench
bench get-app https://github.com/ammardata88-cpu/amytime.git
bench --site your.site install-app amy_time
bench --site your.site migrate
bench build --app amy_time
bench restart
```

المتطلبات: Frappe و ERPNext من 15 إلى 16، Python ≥ 3.10. (HRMS اختياري.)

## أول إعداد / First-time setup

1. افتح **Amy Time Settings**: اضبط طريقة البصمة، حد مطابقة الوجه (الافتراضي 0.5)، أقصى خطأ GPS، وفترات السماح.
2. أنشئ **Amy Location** (اضغط «استخدم موقعي الحالي» أو اختر من الخريطة) ثم **Amy Location Group**.
3. راجع/عدّل الوردية الافتراضية (تُنشأ تلقائيًا: الأحد–الخميس 08:00–16:00) أو أنشئ **Amy Shift Plan**.
4. أنشئ **Amy Employee** (اسم المستخدم + الوردية + مجموعة المواقع)، ثم اضغط **New Activation Code** وسلّم الكود للموظف.
5. الموظف يفتح `https://your.site/amy-time`، يفعّل حسابه، يسجّل وجهه، ويبدأ البصمة.
6. أي جهاز جديد يظهر كطلب في **Amy Registration Request** للاعتماد.

> **مهم:** البوابة تحتاج **HTTPS** (الكاميرا و GPS لا يعملان بدونه إلا على localhost).

## خريطة الـ DocTypes

| الفئة | DocTypes |
|---|---|
| الإعدادات | Amy Time Settings, Amy Location, Amy Location Group, Amy Shift Plan |
| الموظفون | Amy Employee, Amy Device, Amy Registration Request |
| البصمات | Amy Punch, Amy Rejected Punch, Amy Daily Record |
| الطلبات | Amy Time Change, Amy Leave Request, Amy Leave Permission, Amy Overtime Request, Amy Checkout Request, Amy Attendance Request, Amy Justification |
| أخرى | Amy Notification |

أسماء الحقول محفوظة قدر الإمكان من نسخة Afal Time لتسهيل نقل البيانات (export/import بـ Data Import بنفس الأسماء بعد استبدال البادئة).

## البنية / Architecture

- `amy_time/services/` منطق نقي قابل للاختبار (`geo`, `face`, `security`, `schedule`) + طبقة مرتبطة بـ Frappe (`punching`, `auth`, `daily`, `registration`, `requests`, `checkin`).
- `amy_time/api.py` واجهات `@frappe.whitelist`؛ الأخطاء تُرجَع كـ `{ok:false, error:code}` مع HTTP status.
- `dev/gen_doctypes.py` هو **مصدر الحقيقة** لملفات DocType JSON والتقارير والـ Workspace وملف الترجمة — عدّل فيه ثم شغّله، لا تعدّل الـ JSON يدويًا.

## التطوير والاختبار

```bash
python3 dev/gen_doctypes.py        # يعيد توليد الملفات
python3 dev/check_metadata.py      # فحص ثابت للـ metadata
python3 -m unittest amy_time.tests.test_logic -v
```

الـ CI (GitHub Actions) يشغّل الاختبارات على Python 3.10–3.13، ويتأكد أن الملفات المولّدة متزامنة، ويفحص ruff و `node --check`.

## قيود معروفة / Limitations

- لم يُجرَّب على bench حي بعد؛ التوافق مع v15/v16 مبني على اختيار واجهات متوافقة — شغّل `bench migrate` على موقع تجريبي أولًا.
- في v16 قد لا يظهر الـ Workspace في الشريط الجانبي تلقائيًا؛ افتح `/app/amy-time`.
- مطابقة الوجه **بدون liveness detection** (لا تمنع صورة مطبوعة)؛ اعتمد على ربط الجهاز + GPS كطبقات إضافية.
- لا يوجد service worker (البوابة تحتاج اتصالًا).
- لم تُنقل بعد: Console و WebAuthn و Login Throttle (مرحلة ثانية).
- الإشعارات تُخزَّن بلغة مستخدم HR وقت الاعتماد.

## الترخيص

MIT © Amy Tech
