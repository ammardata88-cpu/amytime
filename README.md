# Amy Time — الحضور والموارد البشرية لـ Frappe / ERPNext

**Amy Time** نظام موارد بشرية متكامل ومستقل (لا يحتاج HRMS): ملف الموظف، الحضور والانصراف بالبصمة (الوجه + GPS + الجهاز)، الإجازات، العقود والرواتب، التأمينات، نهاية الخدمة، التوظيف والتقييم — مع بوابة موبايل (PWA) للموظفين ولوحة تحكم كاملة داخل Desk.
يدعم **Frappe / ERPNext v15 و v16**.

*Amy Time is a standalone HR suite for Frappe (employee file, attendance, leave ledger, contracts & payroll with GOSI, end of service, recruitment, appraisal). Attendance: a Frappe app for attendance & check-in/out with face match, GPS geofencing and device binding. Employees use a mobile-first PWA (Arabic-first RTL, English toggle); HR works from Desk. Supports Frappe/ERPNext v15 and v16.*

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

## الموارد البشرية / HR suite (workspace «Amy HR»)

- **ملف الموظف**: بيانات شخصية ووظيفية وهوية/إقامة، أقسام ومسميات، مستندات بتواريخ انتهاء (تنبيه تلقائي ToDo لمديري HR)، عُهد، تقارير الموظفين.
- **الإجازات (دفتر أرصدة Ledger)**: أنواع قابلة للإعداد (سنوية، مرضية بشرائح 100%/75%/بدون أجر، زواج، حج، وفاة، أمومة، بدون راتب)، رصيد سنوي تلقائي لكل سنة خدمة (21 يوم قبل 5 سنوات، 30 بعدها)، ترحيل/انتهاء الرصيد، رصيد افتتاحي، رسوم تأشيرة الخروج والعودة. التخصيص **كامل مقدمًا** وليس شهريًا.
- **العقود والرواتب**: هيكل رواتب (مكونات + نسب)، عقد لكل موظف، **Payroll Run** يولّد قسائم Draft من العقد + سجل الحضور (غياب/تأخير/انصراف مبكر/إضافي) + الإجازات + الجزاءات + الرواتب الإضافية + أقساط السلف؛ اعتماد ثم صرف. يُحتسب الشهر 30 يومًا والشهر الجزئي بالأيام الفعلية، والمكونات الدورية (سكن ربع سنوي مثلًا) تُدفع في شهر استحقاقها وتدخل بقيمتها الشهرية في أساس التأمينات.
- **التأمينات (GOSI)**: حصة الموظف 9.75% من (أساسي + سكن) بحد أقصى 45,000 للسعوديين فقط؛ حصة صاحب العمل إحصائية (الافتراضي 11.75% **قابل للتعديل** — تأكد من النسبة المعتمدة عندك)؛ خيار تحمّل الشركة للحصتين.
- **قيود محاسبية اختيارية**: قيد استحقاق (Draft) وقيد دفع بنكي من *Amy HR Settings*.
- **نهاية الخدمة**: المادة 84 (نصف شهر/سنة لأول 5 سنوات ثم شهر كامل)، والاستقالة بالمادة 85 (أقل من سنتين لا شيء، 2–5 الثلث، 5–10 الثلثان، 10+ كاملة)، الفصل (م80) بدون مكافأة؛ مع رصيد الإجازات والسلف. عند الاعتماد يُوقف حساب الموظف.
- **التوظيف والتقييم**: Job Opening / Job Applicant (تحويل لموظف)، Performance Appraisal بأهداف وأوزان.
- **البوابة**: تبويب «الراتب والإجازة»: أرصدة الإجازات، طلب إجازة بنوع ورصيد ومرفق (صورة)، وقسائم الراتب.
- **التقارير**: Amy Leave Balance, Amy Payroll Register, Amy Expiring Documents (بالإضافة لتقارير الحضور).
- الموظف الذي لا يستخدم التطبيق (`allow_app` غير مفعّل) لا يُحتسب عليه غياب؛ ولا يُحتسب قبل تاريخ التعيين أو بعد آخر يوم عمل.
- الأدوار: **HR Manager** للرواتب والعقود والجزاءات ونهاية الخدمة؛ **HR User** للباقي.
- القواعد مأخوذة من إعدادات نظام Afal ERP الحالي (قراءة فقط) للمطابقة.

## شاشة HR الخارجية / External HR screen — `/amy-hr`

شاشة ويب مستقلة (بدون Desk) لفريق الموارد البشرية، بنفس شكل بوابة الموظفين: **لوحة تحكم** (طلبات معلّقة، حضور اليوم، مسيرات جارية)، **كل الجداول** (موظفين، حضور، إجازات، رواتب، نهاية خدمة، توظيف، إعدادات) بقوائم وبحث وفلاتر ونماذج، أزرار الإجراءات (اعتماد/رفض، توليد القسائم، صرف، كود تفعيل...)، **التقارير** مع تصدير CSV وطباعة، عربي RTL / English، وتعمل على الموبايل.
الدخول بحساب Frappe عادي بدور **HR Manager** أو **HR User** أو **System Manager**؛ والصلاحيات هي نفسها صلاحيات Desk (HR User لا يرى الرواتب). لا تصل الواجهة إلا لجداول وحدة Amy Time.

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
| HR: بيانات أساسية | Amy Department, Amy Designation, Amy Holiday List (+Holiday), Amy Custody Item, Amy Employee Document |
| HR: إجازات | Amy Leave Type, Amy Leave Allocation, Amy Leave Ledger Entry |
| HR: رواتب | Amy Salary Component, Amy Salary Structure, Amy Employment Contract, Amy Employee Advance, Amy Penalty, Amy Additional Salary, Amy Salary Slip, Amy Payroll Run, Amy HR Settings |
| HR: أخرى | Amy End of Service, Amy Job Opening, Amy Job Applicant, Amy Performance Appraisal |

## البنية / Architecture

- `amy_time/services/` منطق نقي قابل للاختبار (`geo`, `face`, `security`, `schedule`, `money`, `leave`, `eos`, `payroll`) + طبقة HR مرتبطة بـ Frappe (`hr_leave`, `hr_payroll`, `hr_eos`) + طبقة مرتبطة بـ Frappe (`punching`, `auth`, `daily`, `registration`, `requests`, `checkin`).
- `amy_time/api.py` واجهات `@frappe.whitelist`؛ الأخطاء تُرجَع كـ `{ok:false, error:code}` مع HTTP status.
- `dev/gen_doctypes.py` هو **مصدر الحقيقة** لملفات DocType JSON والتقارير والـ Workspace وملف الترجمة — عدّل فيه ثم شغّله، لا تعدّل الـ JSON يدويًا.

## التطوير والاختبار

```bash
python3 dev/gen_doctypes.py        # يعيد توليد الملفات
python3 dev/check_metadata.py      # فحص ثابت للـ metadata
python3 dev/check_translations.py # كل نص له ترجمة عربية
bench --site <site> run-tests --app amy_time   # اختبارات تكامل حقيقية (v15 و v16)
python3 -m unittest amy_time.tests.test_logic amy_time.tests.test_hr -v
(cd dev/smoke && npm i && node smoke.js)   # اختبار jsdom للبوابة
```

الـ CI (GitHub Actions) يشغّل الاختبارات على Python 3.10–3.13، ويتأكد أن الملفات المولّدة متزامنة، ويفحص ruff و `node --check`.

## قيود معروفة / Limitations

- جُرِّب فعليًا على Frappe/ERPNext **v15.131** و **v16.66** (تثبيت، إجازات، رواتب، نهاية خدمة، تقارير، بوابة الموظف عبر HTTP، قيود يومية) — ومع ذلك شغّل `bench migrate` على موقع تجريبي أولًا.
- في v16 قد لا يظهر الـ Workspace في الشريط الجانبي تلقائيًا؛ افتح `/app/amy-time`.
- مطابقة الوجه **بدون liveness detection** (لا تمنع صورة مطبوعة)؛ اعتمد على ربط الجهاز + GPS كطبقات إضافية.
- لا يوجد service worker (البوابة تحتاج اتصالًا).
- لم تُنقل بعد: Console و WebAuthn و Login Throttle (مرحلة ثانية).
- راجع قسيمة وقيد تجريبيين على بياناتك قبل الاعتماد على الرواتب في الإنتاج؛ الحسابات مغطاة باختبارات وحدة وتكامل.
- لا يوجد تصدير ملف بنك (WPS)؛ تغيير الراتب في منتصف الشهر يُطبَّق بالعقد الساري آخر الفترة؛ مرفقات الإجازة صور فقط (JPG/PNG).
- الإشعارات تُخزَّن بلغة مستخدم HR وقت الاعتماد.

## الترخيص

MIT © Amy Tech
