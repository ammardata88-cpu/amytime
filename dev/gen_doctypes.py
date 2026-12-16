#!/usr/bin/env python3
"""Generate Amy Time DocType JSON files and the Arabic translation CSV.

The DocType definitions below are the single source of truth. Run from the
repository root:

    python3 dev/gen_doctypes.py

It rewrites ``amy_time/amy_time/doctype/*/<name>.json`` (plus ``__init__.py``)
and ``amy_time/translations/ar.csv``. Controllers (``*.py``) and client scripts
(``*.js``) are hand written and never touched by this script.
"""

from __future__ import annotations

import csv
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, "amy_time")
DOCTYPE_DIR = os.path.join(APP, "amy_time", "doctype")
TRANSLATIONS = os.path.join(APP, "translations", "ar.csv")
MODULE = "Amy Time"
STAMP = "2026-10-10 20:00:00.000000"

TRANSLATE: dict[str, str] = {}


def tr(en: str | None, ar: str | None) -> None:
    if en and ar:
        TRANSLATE.setdefault(en, ar)


def scrub(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def F(fieldname, fieldtype, en=None, ar=None, **kw):
    """Field helper. kw maps 1:1 to DocField keys; `desc`/`desc_ar` for descriptions;
    `opts_ar` is a dict {english option: arabic} for Select options."""
    d: dict = {"fieldname": fieldname, "fieldtype": fieldtype}
    if en:
        d["label"] = en
        tr(en, ar)
    desc = kw.pop("desc", None)
    desc_ar = kw.pop("desc_ar", None)
    if desc:
        d["description"] = desc
        tr(desc, desc_ar)
    opts_ar = kw.pop("opts_ar", None)
    if opts_ar:
        for k, v in opts_ar.items():
            tr(k, v)
    for k, v in kw.items():
        if isinstance(v, bool):
            v = int(v)
        d[k] = v
    return d


def SB(name, en=None, ar=None, **kw):
    return F(name, "Section Break", en, ar, **kw)


def CB(name):
    return F(name, "Column Break")


def emp_block(extra_dept=True):
    """Standard employee link + denormalised name/department."""
    out = [
        F("employee", "Link", "Employee", "الموظف", options="Amy Employee", reqd=True,
          in_list_view=True, in_standard_filter=True, search_index=True),
        F("employee_name", "Data", "Name", "الاسم", read_only=True, in_list_view=True,
          fetch_from="employee.full_name"),
    ]
    if extra_dept:
        out.append(F("department", "Link", "Department", "الإدارة", options="Amy Department",
                     read_only=True, in_standard_filter=True, fetch_from="employee.department"))
    return out


def status_field(options, default, en="Status", ar="الحالة", **kw):
    return F("status", "Select", en, ar, options="\n".join(options), default=default,
             in_list_view=True, in_standard_filter=True, **kw)


STATUS_AR = {"Approved": "معتمد", "Pending": "قيد الانتظار", "Rejected": "مرفوض",
             "Cancelled": "ملغي", "Active": "نشط", "Inactive": "غير نشط", "Blocked": "محظور",
             "Pending Activation": "بانتظار التفعيل", "Not Enrolled": "غير مسجّل",
             "Enrolled": "مسجّل", "IN": "حضور", "OUT": "انصراف", "Open": "مفتوح",
             "Accepted": "مقبول", "Dismissed": "مُتجاهل"}
for _k, _v in STATUS_AR.items():
    tr(_k, _v)

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
WEEKDAYS_AR = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
for _e, _a in zip(WEEKDAYS, WEEKDAYS_AR, strict=True):
    tr(_e, _a)

APPROVAL = ["Pending", "Approved", "Rejected"]

# ---------------------------------------------------------------------------
# DocType specs
# ---------------------------------------------------------------------------

DOCTYPES: list[dict] = []


def add(name, ar, fields, **kw):
    tr(name, ar)
    DOCTYPES.append({"name": name, "fields": fields, **kw})


# --- Settings -------------------------------------------------------------
add("Amy Time Settings", "إعدادات عمي تايم", [
    F("sb_general", "Section Break", "General", "عام"),
    F("portal_title", "Data", "Portal Title", "عنوان البوابة", default="Amy Time"),
    F("token_ttl_days", "Int", "Login Validity (days)", "مدة صلاحية الدخول (يوم)", default="30"),
    CB("cb_general"),
    F("max_failed_attempts", "Int", "Max Failed Logins", "أقصى محاولات دخول فاشلة", default="5"),
    F("lockout_minutes", "Int", "Lockout Duration (minutes)", "مدة الإيقاف المؤقت (دقيقة)", default="15"),

    F("sb_face", "Section Break", "Face Verification", "بصمة الوجه"),
    F("require_face", "Check", "Require Face Verification", "إجبار التحقق من الوجه", default="1"),
    F("punch_method", "Select", "Punch Verification Method", "طريقة التحقق عند التسجيل",
      options="face\nface_or_device\ndevice", default="face",
      desc="face: a face capture on every punch (strongest). face_or_device: the employee chooses. "
           "device: only checks the bound phone, not the employee's identity.",
      desc_ar="الوجه: صورة وجه عند كل حركة (الأقوى). الوجه أو بصمة الجهاز: يختار الموظف. "
              "بصمة الجهاز فقط: يتحقق من قفل الجوال وليس من هوية الموظف.",
      opts_ar={"face": "الوجه", "face_or_device": "الوجه أو بصمة الجهاز", "device": "بصمة الجهاز فقط"}),
    F("face_threshold", "Float", "Match Threshold", "حد التطابق", default="0.5",
      desc="Lower = stricter. Recommended 0.45 - 0.55", desc_ar="أقل = أشد. الموصى به 0.45 - 0.55"),
    CB("cb_face"),
    F("check_duplicate_face", "Check", "Check Duplicate Faces", "فحص تكرار الوجه", default="1",
      desc="Prevents enrolling the same face on two accounts", desc_ar="يمنع تسجيل نفس الوجه على حسابين"),
    F("save_punch_photo", "Check", "Save a Photo With Every Punch", "حفظ صورة مع كل حركة", default="1"),
    F("auto_approve_registration", "Check", "Auto-approve Registration Requests",
      "اعتماد طلبات التسجيل تلقائياً", default="0",
      desc="If off, registration requests need HR approval",
      desc_ar="لو غير مفعل: طلبات التسجيل تحتاج اعتماد من الموارد البشرية"),

    F("sb_loc", "Section Break", "Location", "الموقع"),
    F("require_location", "Check", "Require Presence Inside Location", "إجبار التواجد داخل الموقع", default="1"),
    F("max_gps_accuracy_m", "Int", "Max Accepted GPS Error (m)", "أقصى خطأ GPS مقبول (م)", default="200"),
    F("default_location_group", "Link", "Default Location Group", "مجموعة المواقع الافتراضية",
      options="Amy Location Group"),
    CB("cb_loc"),
    F("allow_pending_outside", "Check", "Allow Outside-location Punch For Approval",
      "السماح بإرسال حركة خارج الموقع للاعتماد", default="1",
      desc="An employee outside the location can send the punch with a reason; it appears in Pending punches",
      desc_ar="الموظف خارج الموقع يقدر يرسل الحركة مع سبب، وتظهر في «الحركات المعلقة»"),

    F("sb_rules", "Section Break", "General Rules", "القواعد العامة"),
    F("device_binding", "Check", "Bind Employee To One Device", "ربط الموظف بجهاز واحد", default="1"),
    F("min_minutes_between_punches", "Int", "Minimum Gap Between Punches (min)",
      "أقل فاصل بين حركتين (دقيقة)", default="1"),
    F("punch_window_hours", "Int", "Overnight Punch Window (hours)", "نافذة حركات الدوام الليلي (ساعة)",
      default="4",
      desc="A punch within this many hours after an overnight shift ends still belongs to that shift's day",
      desc_ar="أي حركة خلال هذه المدة بعد نهاية الدوام الليلي تُحسب على يوم ذلك الدوام"),
    F("late_count_from", "Select", "Count Late Minutes From", "احتساب دقائق التأخير من",
      options="Shift Start\nAfter Grace", default="Shift Start",
      desc="Shift Start: once the grace period is exceeded, late minutes are counted from the shift start. "
           "After Grace: only the minutes beyond the grace period are counted.",
      desc_ar="بداية الدوام: بعد تجاوز فترة السماح تُحسب الدقائق من بداية الدوام. "
              "بعد السماح: تُحسب الدقائق الزائدة عن فترة السماح فقط.",
      opts_ar={"Shift Start": "بداية الدوام", "After Grace": "بعد فترة السماح"}),
    CB("cb_rules"),
    F("default_shift_plan", "Link", "Default Shift Plan", "خطة الدوام الافتراضية", options="Amy Shift Plan"),
    F("sync_employee_checkin", "Check", "Sync Punches With ERPNext", "مزامنة الحركات مع ERPNext", default="1",
      desc="Every approved punch is created as an Employee Checkin for the linked employee (needs HRMS)",
      desc_ar="كل حركة معتمدة تنزل في Employee Checkin للموظف المرتبط (تحتاج HRMS)"),
], issingle=True, permissions=["System Manager", "HR Manager"])

# --- Masters --------------------------------------------------------------
add("Amy Location", "موقع", [
    F("location_name", "Data", "Location Name", "اسم الموقع", reqd=True, unique=True, in_list_view=True),
    F("is_active", "Check", "Active", "مفعل", default="1", in_list_view=True, in_standard_filter=True),
    CB("cb1"),
    F("radius_m", "Int", "Allowed Radius (m)", "نصف القطر المسموح (متر)", reqd=True, default="150",
      in_list_view=True),
    F("address", "Small Text", "Address", "العنوان"),
    SB("sb_map", "Pick the Location on the Map", "حدد الموقع على الخريطة",
       desc="Use the point tool and pick the place; the coordinates fill in automatically",
       desc_ar="اضغط على أداة النقطة وحدد المكان، وسيتم ملء الإحداثيات تلقائياً"),
    F("map", "Geolocation", "Map", "الخريطة"),
    SB("sb_coords", "Coordinates", "الإحداثيات"),
    F("latitude", "Float", "Latitude", "خط العرض Latitude", reqd=True, precision="9"),
    CB("cb2"),
    F("longitude", "Float", "Longitude", "خط الطول Longitude", reqd=True, precision="9"),
], autoname="field:location_name", naming_rule="By fieldname", title_field="location_name")

add("Amy Location Group Item", "عنصر مجموعة مواقع", [
    F("location", "Link", "Location", "الموقع", options="Amy Location", reqd=True, in_list_view=True),
], istable=True)

add("Amy Location Group", "مجموعة مواقع", [
    F("group_name", "Data", "Group Name", "اسم المجموعة", reqd=True, unique=True, in_list_view=True),
    F("allow_anywhere", "Check", "Allow Punching From Anywhere", "السماح بالبصمة من أي مكان", default="0",
      desc="For field staff and external tasks: allows punching from anywhere while recording the coordinates",
      desc_ar="للمندوبين والمهام الخارجية: يسمح بالبصمة من أي مكان مع تسجيل الإحداثيات"),
    F("locations", "Table", "Locations", "المواقع", options="Amy Location Group Item"),
], autoname="field:group_name", naming_rule="By fieldname")

add("Amy Shift Plan Day", "يوم خطة دوام", [
    F("weekday", "Select", "Day", "اليوم", options="\n".join(WEEKDAYS), reqd=True, in_list_view=True),
    F("is_off", "Check", "Day Off", "يوم راحة", default="0", in_list_view=True),
    F("start_time", "Time", "Shift Start", "بداية الدوام", in_list_view=True),
    F("end_time", "Time", "Shift End", "نهاية الدوام", in_list_view=True),
], istable=True)

add("Amy Shift Plan", "خطة دوام", [
    F("plan_name", "Data", "Shift Plan Name", "اسم خطة الدوام", reqd=True, unique=True, in_list_view=True),
    F("is_active", "Check", "Active", "مفعلة", default="1", in_list_view=True),
    CB("cb1"),
    F("grace_in_minutes", "Int", "Late Grace (min)", "فترة السماح للتأخير (دقيقة)", default="10"),
    F("grace_out_minutes", "Int", "Early-leave Grace (min)", "فترة السماح للانصراف المبكر (دقيقة)", default="5"),
    SB("sb_days", "Weekdays", "أيام الأسبوع",
       desc="If the shift end is earlier than its start it is treated as an overnight shift ending the next day",
       desc_ar="لو نهاية الدوام أقل من بدايته يُعتبر دواماً ليلياً ينتهي في اليوم التالي"),
    F("days", "Table", "Days", "الأيام", options="Amy Shift Plan Day"),
], autoname="field:plan_name", naming_rule="By fieldname")

# --- Employee -------------------------------------------------------------
# The HR half of the employee file and every HR DocType live in hr_doctypes.py (same namespace).
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hr_fields.py"),
             encoding="utf-8").read(), "hr_fields.py", "exec"))
add("Amy Employee", "موظف", [
    F("sb_info", "Section Break", "Basic Information", "البيانات الأساسية"),
    F("full_name", "Data", "Name", "الاسم", reqd=True, in_list_view=True, in_global_search=True),
    F("username", "Data", "Username", "اسم المستخدم", unique=True, in_list_view=True,
      in_global_search=True,
      desc="Used by the employee to log in to the app (usually the national / residence ID). Empty = the employee number or ID",
      desc_ar="يستخدمه الموظف للدخول للتطبيق (عادةً رقم الإقامة / الهوية). فارغ = الرقم الوظيفي أو الهوية"),
    F("employee_no", "Data", "Employee No.", "الرقم الوظيفي", in_standard_filter=True),
    F("id_number", "Data", "ID / Iqama Number", "رقم الهوية / الإقامة"),
    CB("cb1"),
    F("department", "Link", "Department", "الإدارة", options="Amy Department", in_standard_filter=True),
    F("designation", "Link", "Designation", "المسمى الوظيفي", options="Amy Designation"),
    F("mobile", "Data", "Mobile", "رقم الجوال", options="Phone"),
    F("email", "Data", "Email", "البريد الإلكتروني", options="Email"),
    F("employee", "Link", "ERPNext Employee", "الموظف في ERPNext", options="Employee",
      desc="Only needed to mirror punches to HRMS Employee Checkin (optional)",
      desc_ar="مطلوب فقط لمزامنة الحركات مع HRMS Employee Checkin (اختياري)"),
    F("sb_status", "Section Break", "Status & Activation", "الحالة والتفعيل"),
    F("status", "Select", "Status", "الحالة", options="Pending Activation\nActive\nInactive",
      default="Pending Activation", in_list_view=True, in_standard_filter=True),
    F("activation_code", "Data", "Activation Code", "كود التفعيل", read_only=True),
    CB("cb2"),
    F("password_hash", "Data", "Password Hash", "تجزئة كلمة المرور", read_only=True, hidden=True, no_copy=True),
    F("failed_attempts", "Int", "Failed Login Attempts", "محاولات دخول فاشلة", read_only=True, default="0"),
    F("last_failed", "Datetime", "Last Failed Attempt", "آخر محاولة فاشلة", read_only=True),
    F("locked_until", "Datetime", "Locked Until", "موقوف حتى", read_only=True),
    F("last_login", "Datetime", "Last Login", "آخر دخول", read_only=True),
    F("sb_work", "Section Break", "Shift & Locations", "الدوام والمواقع"),
    F("shift_plan", "Link", "Shift Plan", "خطة الدوام", options="Amy Shift Plan",
      desc="Empty = the default plan from Settings", desc_ar="فارغ = الخطة الافتراضية من الإعدادات"),
    F("location_group", "Link", "Location Group", "مجموعة المواقع", options="Amy Location Group",
      desc="Empty = the default group from Settings", desc_ar="فارغ = المجموعة الافتراضية من الإعدادات"),
    CB("cb3"),
    F("allow_app", "Check", "Allow Punching From the App", "السماح بالبصمة من التطبيق", default="1"),
    F("allow_anywhere", "Check", "Allow Punching From Anywhere", "السماح بالبصمة من أي مكان", default="0"),
    F("sb_face", "Section Break", "Face", "بصمة الوجه"),
    F("face_status", "Select", "Face Status", "حالة الوجه", options="Not Enrolled\nEnrolled",
      default="Not Enrolled", read_only=True, in_standard_filter=True),
    F("face_photo", "Attach Image", "Face Photo", "صورة الوجه", read_only=True),
    CB("cb4"),
    F("face_preview", "Image", "Photo", "الصورة", options="face_photo"),
    F("face_descriptor", "Long Text", "Face Descriptor", "Face Descriptor", read_only=True, hidden=True,
      no_copy=True),
    *EMPLOYEE_HR_FIELDS,  # noqa: F821 (defined by hr_fields.py)
], autoname="AME-.#####", naming_rule="Expression (old style)", title_field="full_name",
    search_fields="full_name,username,employee_no")

add("Amy Device", "جهاز", [
    *emp_block(extra_dept=False),
    status_field(["Active", "Pending", "Blocked"], "Active", reqd=True),
    CB("cb1"),
    F("device_id", "Data", "Device ID", "معرف الجهاز", reqd=True, read_only=True, search_index=True),
    F("platform", "Data", "Platform", "النظام", read_only=True),
    F("first_seen", "Datetime", "First Seen", "أول استخدام", read_only=True),
    F("last_seen", "Datetime", "Last Seen", "آخر استخدام", read_only=True),
    SB("sb2"),
    F("user_agent", "Small Text", "Device / Browser Details", "تفاصيل الجهاز / المتصفح", read_only=True),
    F("token", "Data", "Token", "Token", read_only=True, hidden=True, no_copy=True, search_index=True),
    F("token_expires", "Datetime", "Token Expires", "انتهاء الجلسة", read_only=True, hidden=True),
], autoname="hash", naming_rule="Random", title_field="employee_name")

add("Amy Registration Request", "طلب تسجيل", [
    *emp_block(),
    F("username", "Data", "Username", "اسم المستخدم", read_only=True),
    F("employee_no", "Data", "Employee No.", "الرقم الوظيفي", read_only=True),
    CB("cb1"),
    status_field(APPROVAL, "Pending", reqd=True, read_only=True),
    F("request_type", "Select", "Request Type", "نوع الطلب", options="Activation\nFace Update\nDevice Change",
      default="Activation", read_only=True, in_list_view=True, in_standard_filter=True,
      opts_ar={"Activation": "تفعيل", "Face Update": "تحديث الوجه", "Device Change": "تغيير الجهاز"}),
    F("rejection_reason", "Small Text", "Rejection Reason", "سبب الرفض"),
    F("approved_by", "Link", "Reviewed By", "تمت المراجعة بواسطة", options="User", read_only=True),
    F("approved_on", "Datetime", "Reviewed On", "تاريخ المراجعة", read_only=True),
    SB("sb_face", "Face & Device", "الوجه والجهاز"),
    F("face_photo", "Attach Image", "Face Photo", "صورة الوجه", read_only=True),
    F("face_preview", "Image", "Photo", "الصورة", options="face_photo"),
    CB("cb2"),
    F("duplicate_of", "Link", "Duplicate Face Of", "وجه مكرر مع", options="Amy Employee", read_only=True,
      desc="Warning: the face matches this employee", desc_ar="تحذير: الوجه مطابق لهذا الموظف"),
    F("duplicate_distance", "Float", "Similarity Score (lower = more similar)",
      "درجة التشابه (أقل = أشبه)", read_only=True),
    F("device_id", "Data", "Device ID", "معرف الجهاز", read_only=True),
    F("user_agent", "Small Text", "Device", "الجهاز", read_only=True),
    F("face_descriptor", "Long Text", "Face Descriptor", "Face Descriptor", read_only=True, hidden=True,
      no_copy=True),
    F("password_hash", "Data", "Password Hash", "تجزئة كلمة المرور", read_only=True, hidden=True, no_copy=True),
], autoname="AMR-.YY.MM.-.#####", naming_rule="Expression (old style)", title_field="employee_name")

# --- Punches --------------------------------------------------------------
add("Amy Punch", "حركة بصمة", [
    *emp_block(),
    F("log_type", "Select", "Punch Type", "نوع الحركة", options="IN\nOUT", reqd=True, in_list_view=True,
      in_standard_filter=True),
    CB("cb1"),
    F("punch_time", "Datetime", "Punch Time", "وقت الحركة", reqd=True, default="Now", in_list_view=True,
      search_index=True),
    F("attendance_date", "Date", "Attendance Day", "يوم الدوام", read_only=True, in_standard_filter=True,
      search_index=True),
    status_field(["Approved", "Pending", "Rejected"], "Approved"),
    F("source", "Select", "Source", "المصدر", options="App\nManual\nRequest", default="Manual",
      in_standard_filter=True, opts_ar={"App": "التطبيق", "Manual": "يدوي", "Request": "طلب"}),
    F("note", "Small Text", "Note / Reason", "ملاحظة / سبب"),
    SB("sb_ev", "Verification Data", "بيانات التحقق"),
    F("photo", "Attach Image", "Punch Photo", "صورة البصمة", read_only=True),
    F("photo_preview", "Image", "Photo", "الصورة", options="photo"),
    F("face_distance", "Float", "Face Distance (lower = more similar)", "مسافة الوجه (أقل = أشبه)",
      read_only=True),
    CB("cb2"),
    F("location", "Link", "Location", "الموقع", options="Amy Location", read_only=True),
    F("distance_m", "Float", "Distance From Location (m)", "المسافة من الموقع (م)", read_only=True),
    F("latitude", "Float", "Latitude", "Latitude", read_only=True, precision="9"),
    F("longitude", "Float", "Longitude", "Longitude", read_only=True, precision="9"),
    F("accuracy_m", "Float", "GPS Accuracy (m)", "دقة GPS (م)", read_only=True),
    F("device_id", "Data", "Device ID", "معرف الجهاز", read_only=True),
    SB("sb_erp", "ERPNext", "ERPNext"),
    F("employee_checkin", "Link", "Employee Checkin", "Employee Checkin", options="Employee Checkin",
      read_only=True),
], autoname="AMP-.YY.MM.-.#####", naming_rule="Expression (old style)", title_field="employee_name",
    sort_field="punch_time")

REJECT_REASONS = ["Face Mismatch", "No Face", "Face Not Enrolled", "Out Of Location", "No Location",
                  "Weak GPS", "Unregistered Device", "Not Allowed", "Too Soon", "Other"]
for _e, _a in zip(REJECT_REASONS, ["الوجه غير مطابق", "لا يوجد وجه", "الوجه غير مسجّل", "خارج الموقع",
                                   "لا يوجد موقع", "GPS ضعيف", "جهاز غير مسجّل", "غير مسموح", "مبكر جداً",
                                   "أخرى"], strict=True):
    tr(_e, _a)

add("Amy Rejected Punch", "حركة مرفوضة", [
    F("employee", "Link", "Employee", "الموظف", options="Amy Employee", reqd=True, in_list_view=True,
      in_standard_filter=True),
    F("employee_name", "Data", "Name", "الاسم", read_only=True, in_list_view=True,
      fetch_from="employee.full_name"),
    F("log_type", "Select", "Punch Type", "نوع الحركة", options="\nIN\nOUT"),
    F("punch_time", "Datetime", "Time", "الوقت", read_only=True, in_list_view=True),
    CB("cb1"),
    F("reason", "Select", "Rejection Reason", "سبب الرفض", options="\n".join(REJECT_REASONS), read_only=True,
      in_list_view=True, in_standard_filter=True),
    F("details", "Small Text", "Details", "التفاصيل", read_only=True),
    F("review_status", "Select", "Review Status", "حالة المراجعة", options="Open\nAccepted\nDismissed",
      default="Open", read_only=True, in_list_view=True, in_standard_filter=True),
    F("punch", "Link", "Created Punch", "الحركة المنشأة", options="Amy Punch", read_only=True),
    SB("sb_ev", "Evidence", "الأدلة"),
    F("photo", "Attach Image", "Captured Photo", "الصورة الملتقطة", read_only=True),
    F("photo_preview", "Image", "Photo", "الصورة", options="photo"),
    F("face_distance", "Float", "Face Distance", "مسافة الوجه", read_only=True),
    CB("cb2"),
    F("location", "Link", "Nearest Location", "أقرب موقع", options="Amy Location", read_only=True),
    F("distance_m", "Float", "Distance (m)", "المسافة (م)", read_only=True),
    F("latitude", "Float", "Latitude", "Latitude", read_only=True, precision="9"),
    F("longitude", "Float", "Longitude", "Longitude", read_only=True, precision="9"),
    F("accuracy_m", "Float", "GPS Accuracy (m)", "دقة GPS (م)", read_only=True),
    F("device_id", "Data", "Device ID", "معرف الجهاز", read_only=True),
], autoname="AMX-.YY.MM.-.#####", naming_rule="Expression (old style)", title_field="employee_name")

# --- Daily record ----------------------------------------------------------
add("Amy Daily Record", "سجل يومي", [
    *emp_block(),
    F("date", "Date", "Date", "التاريخ", reqd=True, in_list_view=True, in_standard_filter=True, search_index=True),
    F("weekday", "Data", "Day", "اليوم", read_only=True),
    CB("cb1"),
    F("status", "Select", "Status", "الحالة", options="\nPresent\nLate\nIncomplete\nAbsent\nOff Day\nOn Leave",
      read_only=True, in_list_view=True, in_standard_filter=True,
      opts_ar={"Present": "حاضر", "Late": "متأخر", "Incomplete": "غير مكتمل", "Absent": "غائب",
               "Off Day": "يوم راحة", "On Leave": "في إجازة"}),
    F("shift_plan", "Link", "Shift Plan", "خطة الدوام", options="Amy Shift Plan", read_only=True),
    F("is_off_day", "Check", "Day Off", "يوم راحة", read_only=True, default="0"),
    SB("sb_t", "Times", "الأوقات"),
    F("shift_start", "Time", "Shift Start", "بداية الدوام", read_only=True),
    F("shift_end", "Time", "Shift End", "نهاية الدوام", read_only=True),
    F("first_in", "Datetime", "First Check-in", "أول حضور", read_only=True, in_list_view=True),
    F("last_out", "Datetime", "Last Check-out", "آخر انصراف", read_only=True, in_list_view=True),
    CB("cb2"),
    F("worked_hours", "Float", "Worked Hours", "ساعات العمل", read_only=True, precision="2"),
    F("late_minutes", "Int", "Late Minutes", "دقائق التأخير", read_only=True),
    F("early_leave_minutes", "Int", "Early-leave Minutes", "دقائق الانصراف المبكر", read_only=True),
    F("permission_minutes", "Int", "Permission Minutes", "دقائق المغادرات", read_only=True),
    F("overtime_minutes", "Int", "Approved Overtime (min)", "العمل الإضافي المعتمد (دقيقة)", read_only=True),
    F("punches_count", "Int", "Punch Count", "عدد الحركات", read_only=True),
    SB("sb_n"),
    F("notes", "Small Text", "Notes", "ملاحظات"),
], autoname="hash", naming_rule="Random", title_field="employee_name", sort_field="date",
    track_changes=False)

# --- Time change ------------------------------------------------------------
add("Amy Time Change", "تغيير دوام", [
    F("employee", "Link", "Employee", "الموظف", options="Amy Employee", reqd=True, in_list_view=True,
      in_standard_filter=True),
    F("employee_name", "Data", "Name", "الاسم", read_only=True, fetch_from="employee.full_name"),
    F("from_date", "Date", "From Date", "من تاريخ", reqd=True, in_list_view=True),
    F("to_date", "Date", "To Date", "إلى تاريخ", reqd=True, in_list_view=True),
    CB("cb1"),
    F("is_off", "Check", "Day Off", "يوم راحة", default="0", in_list_view=True),
    F("start_time", "Time", "New Shift Start", "بداية الدوام الجديد", depends_on="eval:!doc.is_off"),
    F("end_time", "Time", "New Shift End", "نهاية الدوام الجديد", depends_on="eval:!doc.is_off"),
    status_field(["Approved", "Pending", "Rejected"], "Approved"),
    SB("sb"),
    F("reason", "Small Text", "Reason", "السبب"),
], autoname="AMT-.YY.MM.-.#####", naming_rule="Expression (old style)", title_field="employee_name")

# --- Requests ----------------------------------------------------------------
LEAVE_TYPES = ["سنوية", "مرضية", "زواج", "وفاة", "وضع", "حج", "بدون راتب", "أخرى"]
LEAVE_EN = ["Annual", "Sick", "Marriage", "Bereavement", "Maternity", "Hajj", "Unpaid", "Other"]
for _e, _a in zip(LEAVE_EN, LEAVE_TYPES, strict=True):
    tr(_e, _a)

add("Amy Leave Request", "طلب إجازة", [
    *emp_block(extra_dept=False),
    F("leave_type", "Link", "Leave Type", "نوع الإجازة", options="Amy Leave Type", reqd=True,
      in_list_view=True, in_standard_filter=True),
    CB("cb1"),
    F("from_date", "Date", "From Date", "من تاريخ", reqd=True, in_list_view=True),
    F("to_date", "Date", "To Date", "إلى تاريخ", reqd=True, in_list_view=True),
    status_field(["Pending", "Approved", "Rejected", "Cancelled"], "Pending"),
    F("sb_days", "Section Break", "Days & Balance", "الأيام والرصيد"),
    F("days", "Float", "Days Charged", "الأيام المحتسبة", read_only=True, in_list_view=True),
    F("balance_before", "Float", "Balance Before", "الرصيد قبل الطلب", read_only=True),
    CB("cb_days"),
    F("unpaid_equivalent_days", "Float", "Salary Days Lost", "أيام الراتب المفقودة", read_only=True,
      desc="Unpaid or part-paid days, expressed as full days of salary",
      desc_ar="الأيام بدون أجر أو بأجر جزئي، محسوبة كأيام راتب كاملة"),
    F("sb", "Section Break"),
    F("reason", "Small Text", "Notes", "ملاحظات"),
    F("attachment", "Attach", "Attachment", "المرفق"),
    CB("cb2"),
    F("rejection_reason", "Small Text", "Rejection Reason", "سبب الرفض"),
    F("approved_by", "Link", "Reviewed By", "تمت المراجعة بواسطة", options="User", read_only=True),
    F("sb_visa", "Section Break", "Exit / Re-entry Visa (non-Saudi)", "تأشيرة الخروج والعودة (لغير السعوديين)",
      collapsible=True),
    F("needs_visa", "Check", "Needs an Exit / Re-entry Visa", "يحتاج تأشيرة خروج وعودة", default="0"),
    F("visa_type", "Select", "Visa Type", "نوع التأشيرة", options="\nSingle\nMultiple",
      depends_on="needs_visa"),
    F("family_members", "Int", "Family Members Travelling", "عدد أفراد الأسرة المسافرين",
      depends_on="needs_visa"),
    CB("cb_visa"),
    F("visa_paid_by", "Select", "Fee Paid By", "تتحمل الرسوم", options="Company\nEmployee", default="Company",
      depends_on="needs_visa"),
    F("visa_months", "Int", "Visa Months", "أشهر التأشيرة", read_only=True, depends_on="needs_visa"),
    F("visa_fee", "Currency", "Visa Fee", "رسوم التأشيرة", read_only=True, depends_on="needs_visa"),
], autoname="AML-.YY.MM.-.#####", naming_rule="Expression (old style)", title_field="employee_name")

PERM_TYPES = ["Personal", "Work", "Medical", "Assignment", "Work Mission", "Training", "Conference"]
for _e, _a in zip(PERM_TYPES, ["شخصية", "عمل", "طبية", "تكليف", "مهمة عمل", "تدريب", "مؤتمر"], strict=True):
    tr(_e, _a)

add("Amy Leave Permission", "استئذان", [
    *emp_block(),
    F("permission_type", "Select", "Permission Type", "نوع المغادرة", options="\n".join(PERM_TYPES),
      default="Personal", in_list_view=True),
    CB("cb1"),
    F("date", "Date", "Date", "التاريخ", reqd=True, in_list_view=True),
    F("from_time", "Time", "From Time", "من الساعة", reqd=True),
    F("to_time", "Time", "To Time", "إلى الساعة", reqd=True),
    F("minutes", "Int", "Duration (min)", "المدة (دقيقة)", read_only=True),
    SB("sb"),
    F("reason", "Small Text", "Reason", "السبب"),
    CB("cb2"),
    status_field(APPROVAL, "Pending"),
    F("approved_by", "Link", "Reviewed By", "تمت المراجعة بواسطة", options="User", read_only=True),
], autoname="AMQ-.YY.MM.-.#####", naming_rule="Expression (old style)", title_field="employee_name")

add("Amy Overtime Request", "طلب عمل إضافي", [
    *emp_block(),
    CB("cb1"),
    F("date", "Date", "Date", "التاريخ", reqd=True, in_list_view=True),
    F("minutes", "Int", "Overtime Duration (min)", "مدة العمل الإضافي (دقيقة)", reqd=True, in_list_view=True),
    SB("sb"),
    F("reason", "Small Text", "Reason / Work Done", "السبب / العمل المنجز"),
    CB("cb2"),
    status_field(APPROVAL, "Pending"),
    F("approved_by", "Link", "Reviewed By", "تمت المراجعة بواسطة", options="User", read_only=True),
], autoname="AMO-.YY.MM.-.#####", naming_rule="Expression (old style)", title_field="employee_name")

add("Amy Checkout Request", "طلب انصراف", [
    *emp_block(),
    CB("cb1"),
    F("date", "Date", "Date", "التاريخ", reqd=True, in_list_view=True),
    F("time", "Time", "Requested Check-out Time", "وقت الانصراف المطلوب", reqd=True, in_list_view=True),
    SB("sb"),
    F("reason", "Small Text", "Reason", "السبب", reqd=True),
    CB("cb2"),
    status_field(APPROVAL, "Pending"),
    F("approved_by", "Link", "Reviewed By", "تمت المراجعة بواسطة", options="User", read_only=True),
    F("punch", "Link", "Created Punch", "الحركة المنشأة", options="Amy Punch", read_only=True),
], autoname="AMC-.YY.MM.-.#####", naming_rule="Expression (old style)", title_field="employee_name")

add("Amy Attendance Request", "طلب حضور", [
    *emp_block(),
    CB("cb1"),
    F("date", "Date", "Date", "التاريخ", reqd=True, in_list_view=True),
    F("time", "Time", "Requested Check-in Time", "وقت الحضور المطلوب", reqd=True, in_list_view=True),
    SB("sb"),
    F("reason", "Small Text", "Reason", "السبب", reqd=True),
    CB("cb2"),
    status_field(APPROVAL, "Pending"),
    F("approved_by", "Link", "Reviewed By", "تمت المراجعة بواسطة", options="User", read_only=True),
    F("punch", "Link", "Created Punch", "الحركة المنشأة", options="Amy Punch", read_only=True),
], autoname="AMA-.YY.MM.-.#####", naming_rule="Expression (old style)", title_field="employee_name")

JUST_TYPES = ["Late", "Absence", "Early Leave", "Missing Punch", "Other"]
for _e, _a in zip(JUST_TYPES, ["تأخير", "غياب", "انصراف مبكر", "نسيان بصمة", "أخرى"], strict=True):
    tr(_e, _a)

add("Amy Justification", "تبرير", [
    *emp_block(),
    CB("cb1"),
    F("date", "Date", "Date", "التاريخ", reqd=True, in_list_view=True),
    F("justification_type", "Select", "Justification Type", "نوع المبرر", options="\n".join(JUST_TYPES),
      default="Late", in_list_view=True),
    SB("sb"),
    F("reason", "Small Text", "Justification", "المبرر", reqd=True),
    CB("cb2"),
    status_field(APPROVAL, "Pending"),
    F("approved_by", "Link", "Reviewed By", "تمت المراجعة بواسطة", options="User", read_only=True),
], autoname="AMJ-.YY.MM.-.#####", naming_rule="Expression (old style)", title_field="employee_name")

add("Amy Notification", "إشعار", [
    F("title", "Data", "Title", "العنوان", reqd=True, in_list_view=True),
    F("message", "Small Text", "Message", "نص الإشعار", reqd=True),
    CB("cb1"),
    F("target", "Select", "Target", "موجه إلى", options="All\nDepartment\nEmployee", default="All",
      in_list_view=True, in_standard_filter=True,
      opts_ar={"All": "الجميع", "Department": "إدارة", "Employee": "موظف"}),
    F("department", "Link", "Department", "الإدارة", options="Amy Department", depends_on="eval:doc.target=='Department'",
      mandatory_depends_on="eval:doc.target=='Department'"),
    F("employee", "Link", "Employee", "الموظف", options="Amy Employee", depends_on="eval:doc.target=='Employee'",
      mandatory_depends_on="eval:doc.target=='Employee'"),
    F("is_active", "Check", "Active", "مفعل", default="1", in_list_view=True),
    F("posted_on", "Datetime", "Posted On", "تاريخ النشر", default="Now", in_list_view=True),
], autoname="AMN-.YY.MM.-.#####", naming_rule="Expression (old style)", title_field="title",
    sort_field="posted_on")

exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hr_doctypes.py"),
             encoding="utf-8").read(), "hr_doctypes.py", "exec"))

# ---------------------------------------------------------------------------
# Emit
# ---------------------------------------------------------------------------

ROLES_FULL = ["System Manager", "HR Manager", "HR User"]


def perm(role, settings=False):
    p = {"role": role, "read": 1, "write": 1, "create": 1, "delete": 0 if role == "HR User" else 1,
         "report": 1, "export": 1, "print": 1, "email": 1, "share": 1}
    if settings:
        p.pop("report"), p.pop("export")
    return p


def build(spec: dict) -> dict:
    fields = spec["fields"]
    names = [f["fieldname"] for f in fields]
    assert len(names) == len(set(names)), f"duplicate fieldname in {spec['name']}"
    is_table = spec.get("istable", False)
    is_single = spec.get("issingle", False)
    doc = {
        "actions": [],
        "allow_rename": 0,
        "creation": STAMP,
        "doctype": "DocType",
        "engine": "InnoDB",
        "field_order": names,
        "fields": fields,
        "index_web_pages_for_search": 0,
        "links": [],
        "modified": STAMP,
        "modified_by": "Administrator",
        "module": MODULE,
        "name": spec["name"],
        "owner": "Administrator",
        "permissions": [],
        "sort_field": spec.get("sort_field", "creation"),
        "sort_order": "DESC",
        "states": [],
    }
    if is_table:
        doc.update({"istable": 1, "editable_grid": 1})
    elif is_single:
        doc.update({"issingle": 1, "permissions": [perm(r, True) for r in spec["permissions"]]})
    else:
        doc["permissions"] = [perm(r) for r in spec.get("roles", ROLES_FULL)]
        doc["track_changes"] = 1 if spec.get("track_changes", True) else 0
        doc["document_type"] = "Document"
    if spec.get("autoname"):
        doc["autoname"] = spec["autoname"]
    if spec.get("naming_rule"):
        doc["naming_rule"] = spec["naming_rule"]
    if spec.get("title_field"):
        doc["title_field"] = spec["title_field"]
        doc["show_title_field_in_link"] = 1
    if spec.get("search_fields"):
        doc["search_fields"] = spec["search_fields"]
    return doc


WORKSPACE_ROOT = os.path.join(APP, "amy_time", "workspace")
REPORTS = {  # name: (Arabic, reference doctype, roles)
    "Amy Attendance Summary": ("ملخص الحضور", "Amy Daily Record", ROLES_FULL),
    "Amy Daily Attendance": ("الحضور اليومي", "Amy Daily Record", ROLES_FULL),
    "Amy Leave Balance": ("أرصدة الإجازات", "Amy Leave Ledger Entry", ROLES_FULL),
    "Amy Payroll Register": ("كشف الرواتب", "Amy Salary Slip", ["System Manager", "HR Manager"]),
    "Amy Expiring Documents": ("المستندات المنتهية قريباً", "Amy Employee", ROLES_FULL),
}
for _n, (_a, _r, _roles) in REPORTS.items():
    tr(_n, _a)
for _n, _a in {"Amy Time": "عمي تايم", "Attendance": "الحضور", "Employees": "الموظفون",
               "Requests": "الطلبات", "Setup": "الإعداد", "Reports": "التقارير",
               "Punches": "الحركات", "Daily Records": "السجلات اليومية",
               "Rejected Punches": "الحركات المرفوضة", "Registration Requests": "طلبات التسجيل",
               "Settings": "الإعدادات", "Shift Plans": "خطط الدوام", "Locations": "المواقع",
               "Notifications": "الإشعارات"}.items():
    tr(_n, _a)


def _emit_workspace(slug, title, icon, sequence, shortcuts, cards):
    folder = os.path.join(WORKSPACE_ROOT, slug)
    os.makedirs(folder, exist_ok=True)
    for p in (os.path.join(WORKSPACE_ROOT, "__init__.py"), os.path.join(folder, "__init__.py")):
        if not os.path.exists(p):
            open(p, "w").close()
    blocks = [{"id": f"{slug[:4]}hdr0001", "type": "header",
               "data": {"text": f'<span class="h4"><b>{title}</b></span>', "col": 12}}]
    for i, (label, _, _) in enumerate(shortcuts):
        blocks.append({"id": f"{slug[:4]}sc{i:05d}", "type": "shortcut", "data": {"shortcut_name": label, "col": 4}})
    blocks.append({"id": f"{slug[:4]}spc0001", "type": "spacer", "data": {"col": 12}})
    for i, name in enumerate(cards):
        blocks.append({"id": f"{slug[:4]}cd{i:05d}", "type": "card", "data": {"card_name": name, "col": 4}})
    links = []
    for name, items in cards.items():
        links.append({"hidden": 0, "is_query_report": 0, "label": name, "link_count": len(items),
                      "link_type": "DocType", "onboard": 0, "type": "Card Break"})
        for target, ltype in items:
            links.append({"dependencies": "", "hidden": 0, "is_query_report": 1 if ltype == "Report" else 0,
                          "label": target, "link_count": 0, "link_to": target, "link_type": ltype,
                          "onboard": 0, "type": "Link"})
    ws = {
        "app": "amy_time", "charts": [], "content": json.dumps(blocks, ensure_ascii=False),
        "creation": STAMP, "custom_blocks": [], "docstatus": 0, "doctype": "Workspace",
        "for_user": "", "hide_custom": 0, "icon": icon, "idx": 0, "indicator_color": "",
        "is_hidden": 0, "label": title, "links": links, "modified": STAMP,
        "modified_by": "Administrator", "module": MODULE, "name": title, "number_cards": [],
        "owner": "Administrator", "parent_page": "", "public": 1, "quick_lists": [], "roles": [],
        "sequence_id": sequence, "shortcuts": [
            {"color": "Grey", "doc_view": "List", "label": label, "link_to": target, "type": ltype}
            for label, target, ltype in shortcuts],
        "title": title,
    }
    with open(os.path.join(folder, f"{slug}.json"), "w", encoding="utf-8") as fh:
        json.dump(ws, fh, ensure_ascii=False, indent=1)
        fh.write("\n")


for _n, _a in {"Amy HR": "عمي للموارد البشرية", "People": "الأفراد", "Leave": "الإجازات", "Payroll": "الرواتب",
               "Deductions & Additions": "الاستقطاعات والإضافات", "Recruitment & Performance": "التوظيف والأداء",
               "Organisation": "الهيكل التنظيمي", "Payroll Runs": "تشغيل الرواتب", "Salary Slips": "قسائم الرواتب",
               "Leave Requests": "طلبات الإجازة", "Contracts": "العقود", "End of Service": "نهاية الخدمة",
               "Job Openings": "الوظائف الشاغرة", "HR Settings": "إعدادات الموارد البشرية",
               "Documents & Assets": "المستندات والعهد"}.items():
    tr(_n, _a)


def emit_workspace() -> None:
    _emit_workspace(
        "amy_time", "Amy Time", "clock", 90.0,
        [("Employees", "Amy Employee", "DocType"), ("Punches", "Amy Punch", "DocType"),
         ("Daily Records", "Amy Daily Record", "DocType"),
         ("Rejected Punches", "Amy Rejected Punch", "DocType"),
         ("Registration Requests", "Amy Registration Request", "DocType"),
         ("Settings", "Amy Time Settings", "DocType")],
        {
            "Attendance": [("Amy Punch", "DocType"), ("Amy Daily Record", "DocType"),
                           ("Amy Rejected Punch", "DocType"), ("Amy Time Change", "DocType")],
            "Employees": [("Amy Employee", "DocType"), ("Amy Device", "DocType"),
                          ("Amy Registration Request", "DocType")],
            "Requests": [("Amy Leave Request", "DocType"), ("Amy Leave Permission", "DocType"),
                         ("Amy Overtime Request", "DocType"), ("Amy Checkout Request", "DocType"),
                         ("Amy Attendance Request", "DocType"), ("Amy Justification", "DocType")],
            "Setup": [("Amy Time Settings", "DocType"), ("Amy Shift Plan", "DocType"),
                      ("Amy Location", "DocType"), ("Amy Location Group", "DocType"),
                      ("Amy Notification", "DocType")],
            "Reports": [("Amy Attendance Summary", "Report"), ("Amy Daily Attendance", "Report")],
        })
    _emit_workspace(
        "amy_hr", "Amy HR", "users", 91.0,
        [("Employees", "Amy Employee", "DocType"), ("Leave Requests", "Amy Leave Request", "DocType"),
         ("Payroll Runs", "Amy Payroll Run", "DocType"), ("Salary Slips", "Amy Salary Slip", "DocType"),
         ("Contracts", "Amy Employment Contract", "DocType"), ("End of Service", "Amy End of Service", "DocType"),
         ("HR Settings", "Amy HR Settings", "DocType")],
        {
            "People": [("Amy Employee", "DocType"), ("Amy Employment Contract", "DocType"),
                       ("Amy Custody Item", "DocType")],
            "Leave": [("Amy Leave Request", "DocType"), ("Amy Leave Allocation", "DocType"),
                      ("Amy Leave Type", "DocType"), ("Amy Holiday List", "DocType"),
                      ("Amy Leave Ledger Entry", "DocType")],
            "Payroll": [("Amy Payroll Run", "DocType"), ("Amy Salary Slip", "DocType"),
                        ("Amy Salary Structure", "DocType"), ("Amy Salary Component", "DocType")],
            "Deductions & Additions": [("Amy Employee Advance", "DocType"), ("Amy Penalty", "DocType"),
                                       ("Amy Additional Salary", "DocType"), ("Amy End of Service", "DocType")],
            "Recruitment & Performance": [("Amy Job Opening", "DocType"), ("Amy Job Applicant", "DocType"),
                                          ("Amy Performance Appraisal", "DocType")],
            "Organisation": [("Amy Department", "DocType"), ("Amy Designation", "DocType"),
                             ("Amy HR Settings", "DocType")],
            "Reports": [("Amy Leave Balance", "Report"), ("Amy Payroll Register", "Report"),
                        ("Amy Expiring Documents", "Report")],
        })


def emit_reports() -> None:
    for name in REPORTS:
        slug = scrub(name)
        folder = os.path.join(APP, "amy_time", "report", slug)
        os.makedirs(folder, exist_ok=True)
        for p in (os.path.join(APP, "amy_time", "report", "__init__.py"), os.path.join(folder, "__init__.py")):
            if not os.path.exists(p):
                open(p, "w").close()
        doc = {
            "add_total_row": 0, "columns": [], "creation": STAMP, "disable_prepared_report": 0,
            "disabled": 0, "docstatus": 0, "doctype": "Report", "filters": [], "idx": 0,
            "is_standard": "Yes", "modified": STAMP, "modified_by": "Administrator", "module": MODULE,
            "name": name, "owner": "Administrator", "prepared_report": 0, "ref_doctype": REPORTS[name][1],
            "report_name": name, "report_type": "Script Report",
            "roles": [{"role": r} for r in REPORTS[name][2]],
        }
        with open(os.path.join(folder, f"{slug}.json"), "w", encoding="utf-8") as fh:
            json.dump(doc, fh, ensure_ascii=False, indent=1)
            fh.write("\n")


# Strings that only appear in controllers / client scripts (not in DocType metadata).
EXTRA_AR = {
    "'To Time' must be after 'From Time' on the same day.": "«إلى وقت» يجب أن يكون بعد «من وقت» في نفس اليوم.",
    "A daily record for {0} on {1} already exists: {2}": "يوجد سجل يومي للموظف {0} بتاريخ {1} بالفعل: {2}",
    "A leave cannot be longer than one year.": "لا يمكن أن تزيد الإجازة عن سنة.",
    "A permission cannot be longer than 12 hours.": "لا يمكن أن يزيد الإذن عن 12 ساعة.",
    "A time change cannot span more than one year.": "لا يمكن أن يمتد تغيير المواعيد لأكثر من سنة.",
    "Accept as Punch": "اعتماد كبصمة",
    "Accepted from rejected punch {0} ({1})": "تم القبول من البصمة المرفوضة {0} ({1})",
    "Actions": "إجراءات",
    "Activation code: <b style='font-size:1.3em;letter-spacing:2px'>{0}</b> — give it to the employee together with the username and the portal link ({1}).": "كود التفعيل: <b style='font-size:1.3em;letter-spacing:2px'>{0}</b> — سلّمه للموظف مع اسم المستخدم ورابط البوابة ({1}).",
    "Allowed Radius must be between 10 and 5000 metres.": "نطاق السماح لازم يكون بين 10 و5000 متر.",
    "Approve": "اعتماد",
    "Choose a range of at most one year.": "اختار فترة لا تزيد عن سنة.",
    "Choose the department this notification is for.": "اختار القسم الموجّه له الإشعار.",
    "Choose the employee this notification is for.": "اختار الموظف الموجّه له الإشعار.",
    "Could not read your position. Allow location access and try again.": "تعذّر تحديد موقعك. اسمح بالوصول للموقع وحاول تاني.",
    "Create an approved punch at the original time?": "إنشاء بصمة معتمدة في وقتها الأصلي؟",
    "Devices": "الأجهزة",
    "Dismiss": "تجاهل",
    "Geolocation is not available in this browser.": "تحديد الموقع غير متاح في هذا المتصفح.",
    "Grace periods cannot be negative.": "فترات السماح لا يمكن أن تكون سالبة.",
    "Latitude / Longitude are out of range.": "خط العرض / خط الطول خارج النطاق المسموح.",
    "Lockout Duration must be at least 1 minute.": "مدة الإيقاف لازم تكون دقيقة على الأقل.",
    "Login Validity must be between 1 and 365 days.": "صلاحية الدخول لازم تكون بين 1 و365 يوم.",
    "Match Threshold must be between 0.2 and 0.9 (recommended 0.45 - 0.55).": "حد التطابق لازم يكون بين 0.2 و0.9 (الموصى به 0.45 - 0.55).",
    "Max Accepted GPS Error must be at least 10 metres.": "أقصى خطأ GPS مقبول لازم يكون 10 متر على الأقل.",
    "Max Failed Logins must be at least 3.": "أقصى عدد محاولات دخول فاشلة لازم يكون 3 على الأقل.",
    "Minimum Gap Between Punches cannot be negative.": "أقل فاصل بين البصمات لا يمكن أن يكون سالبًا.",
    "New Activation Code": "كود تفعيل جديد",
    "Only employees waiting for activation have an activation code.": "كود التفعيل موجود فقط للموظفين في انتظار التفعيل.",
    "Overnight Punch Window must be between 0 and 12 hours.": "نافذة البصمة الليلية لازم تكون بين 0 و12 ساعة.",
    "Overtime Duration must be between 1 and 1440 minutes.": "مدة العمل الإضافي لازم تكون بين 1 و1440 دقيقة.",
    "Please pick the location on the map or enter its coordinates.": "من فضلك حدد الموقع على الخريطة أو اكتب الإحداثيات.",
    "Punch Time cannot be in the future.": "وقت البصمة لا يمكن أن يكون في المستقبل.",
    "Punch Type must be IN or OUT.": "نوع البصمة لازم يكون حضور (IN) أو انصراف (OUT).",
    "Punch accepted": "تم قبول البصمة",
    "Punch method is 'device only': the face check will not be applied to punches.": "طريقة البصمة «الجهاز فقط»: لن يتم فحص الوجه عند البصمة.",
    "Punch type is missing; create the punch manually instead.": "نوع البصمة غير موجود؛ أنشئ البصمة يدويًا بدلًا من ذلك.",
    "Punches of the Day": "بصمات اليوم",
    "Recalculate": "إعادة الحساب",
    "Reject": "رفض",
    "Reject Request": "رفض الطلب",
    "Request approved": "تم قبول الطلب",
    "Request rejected": "تم رفض الطلب",
    "Reset Face": "إعادة تعيين الوجه",
    "Reset Password": "إعادة تعيين كلمة المرور",
    "Row {0}: location {1} is listed twice.": "الصف {0}: الموقع {1} مكرر.",
    "Row {0}: set both shift start and end for {1}, or mark it as a day off.": "الصف {0}: حدد بداية ونهاية الوردية ليوم {1}، أو اجعله يوم إجازة.",
    "Row {0}: shift start and end cannot be the same.": "الصف {0}: بداية ونهاية الوردية لا يمكن أن تتطابقا.",
    "Row {0}: {1} is listed twice.": "الصف {0}: {1} مكرر.",
    "Set the new shift start and end, or mark the period as a day off.": "حدد بداية ونهاية الوردية الجديدة، أو اعتبر الفترة إجازة.",
    "Shift start and end cannot be the same.": "بداية ونهاية الوردية لا يمكن أن تتطابقا.",
    "Superseded by a newer request": "تم استبداله بطلب أحدث",
    "The employee will have to activate again with a new code. Continue?": "الموظف هيحتاج يفعّل حسابه تاني بكود جديد. متابعة؟",
    "The enrolled face will be deleted. The employee must enroll again. Continue?": "هيتم حذف الوجه المسجّل والموظف لازم يسجّله من جديد. متابعة؟",
    "The face matches another employee. Approve anyway?": "الوجه مطابق لموظف آخر. اعتماد على أي حال؟",
    "The face matches employee {0}. Review the photos; approve only if this is not a duplicate account.": "الوجه مطابق للموظف {0}. راجع الصور، ولا تعتمد إلا لو الحساب مش مكرر.",
    "This employee is Active but has no password yet, so they cannot log in. Use 'Reset Password' to issue an activation code.": "الموظف نشط لكن مالوش كلمة مرور، فمش هيقدر يدخل. استخدم «إعادة تعيين كلمة المرور» لإصدار كود تفعيل.",
    "This group has no locations: employees using it will not be able to punch (unless 'anywhere' is allowed).": "المجموعة دي مفيهاش مواقع: الموظفين عليها مش هيقدروا يبصموا (إلا لو «من أي مكان» مسموح).",
    "This period overlaps another leave request: {0}": "الفترة دي متداخلة مع طلب إجازة آخر: {0}",
    "This record was already reviewed.": "السجل ده اتراجع قبل كده.",
    "This request has already been reviewed.": "الطلب ده اتراجع قبل كده.",
    "To Date cannot be before From Date.": "تاريخ النهاية لا يمكن أن يسبق تاريخ البداية.",
    "Unlock Account": "فك إيقاف الحساب",
    "Use My Current Position": "استخدم موقعي الحالي",
    "Username is required and cannot contain spaces.": "اسم المستخدم مطلوب ولا يجوز أن يحتوي على مسافات.",
    "Username is too long.": "اسم المستخدم طويل جدًا.",
    "View": "عرض",
    "Warning: this face matches employee <b>{0}</b> (score {1}). Compare the photos before approving.": "تنبيه: الوجه ده مطابق للموظف <b>{0}</b> (النتيجة {1}). قارن الصور قبل الاعتماد.",
    "You are not permitted to do this.": "غير مسموح لك بتنفيذ ده.",
    "Your punch at {0} was accepted by HR.": "تم قبول بصمتك الخاصة بـ {0} من الموارد البشرية.",
    "Your {0} request was approved.": "تم قبول طلب {0} الخاص بك.",
    "Your {0} request was rejected.": "تم رفض طلب {0} الخاص بك.",
    "Your {0} request was rejected. {1}": "تم رفض طلب {0} الخاص بك. {1}",
    "check-in": "الحضور",
    "check-out": "الانصراف",
    "justification": "التبرير",
    "leave": "الإجازة",
    "overtime": "العمل الإضافي",
    "permission": "الإذن",
    "{0} cannot be in the future.": "{0} لا يمكن أن يكون في المستقبل.",
    "{0} request approved": "تم قبول طلب {0}",
    "{0} request rejected": "تم رفض طلب {0}",
}


exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hr_translations.py"),
             encoding="utf-8").read(), "hr_translations.py", "exec"))
EXTRA_AR.update(HR_EXTRA_AR)  # noqa: F821 (defined by hr_translations.py)


def main() -> int:
    for _en, _ar in EXTRA_AR.items():
        tr(_en, _ar)
    emit_workspace()
    emit_reports()
    for spec in DOCTYPES:
        slug = scrub(spec["name"])
        folder = os.path.join(DOCTYPE_DIR, slug)
        os.makedirs(folder, exist_ok=True)
        init = os.path.join(folder, "__init__.py")
        if not os.path.exists(init):
            open(init, "w").close()
        with open(os.path.join(folder, f"{slug}.json"), "w", encoding="utf-8") as fh:
            json.dump(build(spec), fh, ensure_ascii=False, indent=1)
            fh.write("\n")
    os.makedirs(os.path.dirname(TRANSLATIONS), exist_ok=True)
    with open(TRANSLATIONS, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        for en in sorted(TRANSLATE):
            w.writerow([en, TRANSLATE[en]])
    print(f"generated {len(DOCTYPES)} doctypes, {len(TRANSLATE)} translations")
    return 0


if __name__ == "__main__":
    sys.exit(main())
