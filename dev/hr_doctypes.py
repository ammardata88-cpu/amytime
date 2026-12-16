# Executed inside gen_doctypes.py's namespace. Amy HR: masters, leave, payroll, end of service,
# recruitment and appraisal. Payroll-sensitive DocTypes are restricted to HR Manager.

HR_MANAGERS = ["System Manager", "HR Manager"]

for _en, _ar in {
    "Draft": "مسودة", "Submitted": "مُقدَّم", "Acknowledged": "تم الاطلاع", "Slips Generated": "تم إنشاء القسائم",
    "Paid": "مدفوع", "Closed": "مغلق", "Repaying": "قيد السداد", "On Hold": "معلّق", "Applied": "تقدّم",
    "Screening": "فرز", "Interview": "مقابلة", "Offer": "عرض وظيفي", "Hired": "تم التعيين",
    "Earning": "استحقاق", "Deduction": "استقطاع", "Fixed": "ثابت", "Percent of Basic": "نسبة من الأساسي",
    "Ended": "منتهي", "Any": "الكل", "Allocation": "تخصيص", "Leave": "إجازة", "Encashment": "تعويض نقدي",
    "Adjustment": "تعديل", "Expiry": "انتهاء صلاحية", "None": "لا يوجد", "Per Minute": "بالدقيقة",
    "Open": "مفتوح", "Issued": "مُسلَّم", "Returned": "مُرجَع", "Lost": "مفقود", "Warning": "إنذار",
    "Days Deduction": "خصم أيام", "Fixed Amount": "مبلغ ثابت", "Company": "الشركة", "Employee": "الموظف",
    "Single": "مفرد", "Multiple": "متعدد", "Open Ended": "غير محدد المدة", "Fixed Term": "محدد المدة",
    "Outstanding": "متميز", "Exceeds Expectations": "يفوق التوقعات", "Meets Expectations": "يحقق التوقعات",
    "Needs Improvement": "يحتاج تحسين", "Gross": "الإجمالي", "Basic": "الأساسي",
    "Termination / Contract End": "إنهاء من الشركة / انتهاء العقد", "Resignation": "استقالة",
    "Dismissal (Art. 80)": "فصل (م80)", "Retirement / Force Majeure / Special Case": "تقاعد / قوة قاهرة / حالة خاصة",
    "Allowance": "بدل", "Other": "أخرى",
}.items():
    tr(_en, _ar)

MONTHS = "\n".join(str(m) for m in range(1, 13))

# --- Organisation ---------------------------------------------------------------
add("Amy Department", "إدارة", [
    F("department_name", "Data", "Department Name", "اسم الإدارة", reqd=True, unique=True, in_list_view=True),
    F("manager", "Link", "Manager", "المدير", options="Amy Employee"),
    F("is_active", "Check", "Active", "مفعلة", default="1", in_list_view=True),
], autoname="field:department_name", naming_rule="By fieldname")

add("Amy Designation", "مسمى وظيفي", [
    F("designation_name", "Data", "Designation", "المسمى الوظيفي", reqd=True, unique=True, in_list_view=True),
    F("is_active", "Check", "Active", "مفعل", default="1", in_list_view=True),
], autoname="field:designation_name", naming_rule="By fieldname")

add("Amy Holiday", "عطلة رسمية", [
    F("holiday_date", "Date", "Date", "التاريخ", reqd=True, in_list_view=True),
    F("description", "Data", "Description", "الوصف", in_list_view=True),
], istable=True)

add("Amy Holiday List", "قائمة إجازات رسمية", [
    F("list_name", "Data", "List Name", "اسم القائمة", reqd=True, unique=True, in_list_view=True),
    F("year", "Int", "Year", "السنة", in_list_view=True),
    F("holidays", "Table", "Holidays", "العطلات", options="Amy Holiday"),
], autoname="field:list_name", naming_rule="By fieldname")

add("Amy Employee Document", "مستند موظف", [
    F("doc_type", "Select", "Document", "المستند", reqd=True, in_list_view=True,
      options="National ID\nIqama\nPassport\nDriving License\nMedical Insurance\nWork Permit\nCertificate\nContract\nOther",
      opts_ar={"Driving License": "رخصة قيادة", "Medical Insurance": "تأمين طبي", "Work Permit": "رخصة عمل",
               "Certificate": "شهادة", "Contract": "عقد"}),
    F("doc_number", "Data", "Number", "الرقم", in_list_view=True),
    F("issue_date", "Date", "Issued On", "تاريخ الإصدار"),
    F("expiry_date", "Date", "Expires On", "تاريخ الانتهاء", in_list_view=True),
    F("attachment", "Attach", "File", "الملف"),
    F("notes", "Data", "Notes", "ملاحظات"),
], istable=True)

add("Amy Custody Item", "عهدة", [
    *emp_block(extra_dept=False),
    F("item_type", "Data", "Item Type", "نوع العهدة", reqd=True, in_list_view=True),
    F("description", "Data", "Description", "الوصف", in_list_view=True),
    CB("cb1"),
    F("serial_no", "Data", "Serial No.", "الرقم التسلسلي"),
    F("value", "Currency", "Value", "القيمة"),
    F("issued_on", "Date", "Issued On", "تاريخ التسليم", default="Today"),
    F("returned_on", "Date", "Returned On", "تاريخ الإرجاع"),
    status_field(["Issued", "Returned", "Lost"], "Issued"),
], autoname="ACU-.#####", naming_rule="Expression (old style)", title_field="employee_name")

# --- Settings -----------------------------------------------------------------------
add("Amy HR Settings", "إعدادات الموارد البشرية", [
    F("sb_pay", "Section Break", "Payroll Rules", "قواعد الرواتب"),
    F("days_in_month", "Int", "Salary Days per Month", "أيام الشهر للراتب", default="30"),
    F("hours_per_day", "Float", "Working Hours per Day", "ساعات العمل اليومية", default="8"),
    F("overtime_multiplier", "Float", "Overtime Multiplier", "معامل العمل الإضافي", default="1.5",
      desc="Overtime pay = basic / 30 / hours per day x multiplier x hours",
      desc_ar="أجر الإضافي = الأساسي ÷ 30 ÷ ساعات اليوم × المعامل × الساعات"),
    CB("cb_pay"),
    F("late_policy", "Select", "Deduct for Lateness", "خصم التأخير", options="None\nPer Minute", default="None",
      desc="Per Minute deducts late + early-leave minutes at the daily rate / working minutes",
      desc_ar="بالدقيقة: يخصم دقائق التأخير والانصراف المبكر بمعدل اليوم ÷ دقائق العمل"),
    F("deduct_absence", "Check", "Deduct Absent Days", "خصم أيام الغياب", default="1"),
    F("exclude_incomplete", "Check", "Treat Incomplete Days as Present", "اعتبار اليوم الناقص حضوراً", default="1",
      desc="A day with a missing punch is not deducted until HR fixes it",
      desc_ar="اليوم الذي ينقصه بصمة لا يُخصم إلى أن تصحّحه الموارد البشرية"),

    F("sb_gosi", "Section Break", "Social Insurance (GOSI)", "التأمينات الاجتماعية"),
    F("gosi_saudi_only", "Check", "Apply to Saudi Nationals Only", "للسعوديين فقط", default="1"),
    F("gosi_employee_rate", "Percent", "Employee Share %", "نسبة الموظف %", default="9.75"),
    F("gosi_employer_rate", "Percent", "Employer Share %", "نسبة صاحب العمل %", default="11.75",
      desc="Confirm the employer rate with your accountant before the first real payroll",
      desc_ar="أكّد نسبة صاحب العمل مع المحاسب قبل أول رواتب فعلية"),
    CB("cb_gosi"),
    F("gosi_cap", "Currency", "Maximum Insurable Wage", "الحد الأقصى لأجر الاشتراك", default="45000"),

    F("sb_leave", "Section Break", "Leave", "الإجازات"),
    F("annual_leave_type", "Link", "Annual Leave Type", "نوع الإجازة السنوية", options="Amy Leave Type"),
    F("annual_days_short", "Float", "Annual Days (under threshold)", "الأيام السنوية (أقل من الحد)", default="21"),
    F("annual_days_long", "Float", "Annual Days (threshold and above)", "الأيام السنوية (من الحد فأكثر)", default="30"),
    CB("cb_leave"),
    F("annual_threshold_years", "Float", "Service Years Threshold", "حد سنوات الخدمة", default="5"),
    F("default_holiday_list", "Link", "Default Holiday List", "قائمة الإجازات الافتراضية",
      options="Amy Holiday List"),
    F("auto_allocate_leave", "Check", "Allocate Annual Leave Automatically", "تخصيص الإجازة السنوية تلقائياً",
      default="1"),

    F("sb_docs", "Section Break", "Document Reminders", "تنبيهات المستندات"),
    F("expiry_alert_days", "Int", "Alert Before Expiry (days)", "تنبيه قبل الانتهاء (يوم)", default="60"),

    F("sb_acc", "Section Break", "Accounting (optional)", "المحاسبة (اختياري)",
      desc="When enabled an approved payroll run posts an accrual journal entry in ERPNext",
      desc_ar="عند التفعيل يُنشئ اعتماد تشغيل الرواتب قيد استحقاق في ERPNext"),
    F("post_journal_entry", "Check", "Post Payroll Journal Entry", "ترحيل قيد الرواتب", default="0"),
    F("company", "Link", "Company", "الشركة", options="Company", depends_on="post_journal_entry"),
    F("cost_center", "Link", "Cost Center", "مركز التكلفة", options="Cost Center", depends_on="post_journal_entry"),
    CB("cb_acc"),
    F("salary_expense_account", "Link", "Salary Expense Account", "حساب مصروف الرواتب", options="Account",
      depends_on="post_journal_entry"),
    F("payroll_payable_account", "Link", "Payroll Payable Account", "حساب الرواتب المستحقة", options="Account",
      depends_on="post_journal_entry"),
    F("gosi_payable_account", "Link", "Social Insurance Payable Account", "حساب التأمينات المستحقة",
      options="Account", depends_on="post_journal_entry"),
    F("advance_account", "Link", "Employee Advances Account", "حساب سلف الموظفين", options="Account",
      depends_on="post_journal_entry"),
    F("other_deductions_account", "Link", "Other Deductions Account", "حساب الاستقطاعات الأخرى",
      options="Account", depends_on="post_journal_entry"),
    F("bank_account", "Link", "Salary Bank Account", "حساب بنك الرواتب", options="Account",
      depends_on="post_journal_entry"),
], issingle=True, permissions=HR_MANAGERS)

# --- Leave ---------------------------------------------------------------------------------
add("Amy Leave Pay Tier", "شريحة أجر إجازة", [
    F("from_day", "Int", "From Day", "من اليوم", reqd=True, in_list_view=True),
    F("to_day", "Int", "To Day (0 = open)", "إلى اليوم (0 = مفتوح)", in_list_view=True),
    F("pay_percent", "Percent", "Paid %", "نسبة الأجر %", reqd=True, in_list_view=True),
], istable=True)

add("Amy Leave Type", "نوع إجازة", [
    F("leave_type_name", "Data", "Leave Type", "نوع الإجازة", reqd=True, unique=True, in_list_view=True),
    F("is_active", "Check", "Active", "مفعل", default="1", in_list_view=True, in_standard_filter=True),
    F("show_in_portal", "Check", "Employees Can Request It", "يظهر للموظفين في البوابة", default="1"),
    CB("cb1"),
    F("is_balance_based", "Check", "Uses a Leave Balance", "يعتمد على رصيد", default="0", in_list_view=True,
      desc="Annual leave: days are taken from the employee's balance",
      desc_ar="الإجازة السنوية: تُخصم الأيام من رصيد الموظف"),
    F("carry_forward", "Check", "Carry Forward Unused Days", "ترحيل الرصيد غير المستخدم", default="1",
      depends_on="is_balance_based"),
    F("allow_negative", "Check", "Allow Negative Balance", "السماح برصيد سالب", default="0",
      depends_on="is_balance_based"),
    F("sb_rules", "Section Break", "Rules", "القواعد"),
    F("pay_percent", "Percent", "Paid %", "نسبة الأجر %", default="100",
      desc="Used when no pay tiers are defined. 0 = unpaid leave",
      desc_ar="تُستخدم لو لا توجد شرائح. صفر = إجازة بدون راتب"),
    F("max_days_per_year", "Float", "Maximum Days per Year", "أقصى أيام في السنة",
      desc="0 = no limit", desc_ar="0 = بلا حد"),
    F("include_holidays", "Check", "Count Weekends and Holidays", "احتساب العطلات الأسبوعية والرسمية",
      default="0"),
    CB("cb2"),
    F("requires_attachment", "Check", "Requires a Supporting Document", "يتطلب مستنداً داعماً", default="0",
      desc="For example a medical certificate for sick leave", desc_ar="مثل التقرير الطبي للإجازة المرضية"),
    F("once_in_tenure", "Check", "Once During Employment", "مرة واحدة طوال الخدمة", default="0",
      desc="Marriage, Hajj", desc_ar="الزواج، الحج"),
    F("gender", "Select", "Applies To", "تنطبق على", options="Any\nMale\nFemale", default="Any"),
    F("sb_tiers", "Section Break", "Pay Tiers", "شرائح الأجر",
      desc="Example sick leave: 1-30 at 100%, 31-90 at 75%, 91+ at 0%",
      desc_ar="مثال المرضية: 1-30 بـ100%، 31-90 بـ75%، 91 فأكثر بـ0%"),
    F("tiers", "Table", "Pay Tiers", "شرائح الأجر", options="Amy Leave Pay Tier"),
], autoname="field:leave_type_name", naming_rule="By fieldname")

add("Amy Leave Allocation", "تخصيص إجازة", [
    *emp_block(extra_dept=False),
    F("leave_type", "Link", "Leave Type", "نوع الإجازة", options="Amy Leave Type", reqd=True, in_list_view=True),
    CB("cb1"),
    F("from_date", "Date", "From Date", "من تاريخ", reqd=True, in_list_view=True),
    F("to_date", "Date", "To Date", "إلى تاريخ", reqd=True, in_list_view=True),
    F("days", "Float", "Days", "الأيام", reqd=True, in_list_view=True),
    status_field(["Active", "Cancelled"], "Active"),
    F("source", "Select", "Source", "المصدر", options="Manual\nAutomatic\nOpening Balance", default="Manual",
      read_only=True, opts_ar={"Manual": "يدوي", "Automatic": "تلقائي", "Opening Balance": "رصيد افتتاحي"}),
    F("remarks", "Small Text", "Remarks", "ملاحظات"),
], autoname="ALA-.YY.-.#####", naming_rule="Expression (old style)", title_field="employee_name")

add("Amy Leave Ledger Entry", "حركة رصيد إجازة", [
    F("employee", "Link", "Employee", "الموظف", options="Amy Employee", reqd=True, in_list_view=True,
      in_standard_filter=True, search_index=True),
    F("leave_type", "Link", "Leave Type", "نوع الإجازة", options="Amy Leave Type", reqd=True, in_list_view=True,
      in_standard_filter=True, search_index=True),
    F("posting_date", "Date", "Date", "التاريخ", reqd=True, in_list_view=True),
    F("days", "Float", "Days (+ added / - used)", "الأيام (+ إضافة / - استهلاك)", reqd=True, in_list_view=True),
    CB("cb1"),
    F("entry_type", "Select", "Type", "النوع", options="Allocation\nLeave\nEncashment\nAdjustment\nExpiry",
      reqd=True, in_list_view=True, in_standard_filter=True),
    F("reference_doctype", "Data", "Reference DocType", "نوع المرجع", read_only=True),
    F("reference_name", "Data", "Reference", "المرجع", read_only=True, search_index=True),
    F("remarks", "Small Text", "Remarks", "ملاحظات"),
], autoname="hash", naming_rule="Random", sort_field="posting_date", track_changes=False)

# --- Salary & contracts ---------------------------------------------------------------------
add("Amy Salary Component", "مكوّن راتب", [
    F("component_name", "Data", "Component", "المكوّن", reqd=True, unique=True, in_list_view=True),
    F("type", "Select", "Type", "النوع", options="Earning\nDeduction", reqd=True, in_list_view=True,
      in_standard_filter=True),
    F("is_active", "Check", "Active", "مفعل", default="1"),
    CB("cb1"),
    F("is_basic", "Check", "Basic Salary", "الراتب الأساسي", default="0", depends_on="eval:doc.type=='Earning'",
      desc="Overtime and penalty days are based on this component",
      desc_ar="يُبنى عليه الأجر الإضافي وخصم أيام الجزاء"),
    F("depends_on_payment_days", "Check", "Depends on Payment Days", "يعتمد على أيام الدفع", default="1",
      depends_on="eval:doc.type=='Earning'",
      desc="Pro-rated for part months and reduced by absence / unpaid leave",
      desc_ar="يُحتسب بالتناسب للشهر الجزئي ويتأثر بالغياب والإجازة بدون راتب"),
    F("insurable", "Check", "Counts for Social Insurance", "يدخل في أساس التأمينات", default="0",
      depends_on="eval:doc.type=='Earning'"),
    F("counts_for_eos", "Check", "Counts for End of Service Wage", "يدخل في أجر نهاية الخدمة", default="1",
      depends_on="eval:doc.type=='Earning'"),
], autoname="field:component_name", naming_rule="By fieldname")

add("Amy Salary Structure Line", "سطر هيكل راتب", [
    F("component", "Link", "Component", "المكوّن", options="Amy Salary Component", reqd=True, in_list_view=True),
    F("amount_type", "Select", "Amount Type", "نوع القيمة", options="Fixed\nPercent of Basic", default="Fixed",
      in_list_view=True),
    F("value", "Float", "Value", "القيمة", reqd=True, in_list_view=True,
      desc="An amount, or a percentage of the basic salary", desc_ar="مبلغ أو نسبة من الأساسي"),
], istable=True)

add("Amy Salary Structure", "هيكل راتب", [
    F("structure_name", "Data", "Structure Name", "اسم الهيكل", reqd=True, unique=True, in_list_view=True),
    F("is_active", "Check", "Active", "مفعل", default="1", in_list_view=True),
    F("lines", "Table", "Components", "المكوّنات", options="Amy Salary Structure Line"),
], autoname="field:structure_name", naming_rule="By fieldname")

add("Amy Contract Line", "سطر عقد", [
    F("component", "Link", "Component", "المكوّن", options="Amy Salary Component", reqd=True, in_list_view=True),
    F("amount", "Currency", "Monthly Amount", "المبلغ الشهري", reqd=True, in_list_view=True),
], istable=True)

add("Amy Employment Contract", "عقد عمل", [
    *emp_block(),
    F("contract_type", "Select", "Contract Type", "نوع العقد", options="Fixed Term\nOpen Ended", default="Fixed Term",
      in_list_view=True),
    CB("cb1"),
    F("start_date", "Date", "Start Date", "تاريخ البداية", reqd=True, in_list_view=True),
    F("end_date", "Date", "End Date", "تاريخ النهاية", depends_on="eval:doc.contract_type=='Fixed Term'"),
    status_field(["Draft", "Active", "Ended", "Cancelled"], "Draft"),
    F("sb_pay", "Section Break", "Salary", "الراتب"),
    F("salary_structure", "Link", "Salary Structure", "هيكل الراتب", options="Amy Salary Structure",
      desc="Pick a structure and press 'Fill From Structure'", desc_ar="اختر هيكلاً ثم اضغط «ملء من الهيكل»"),
    F("lines", "Table", "Salary Components", "مكوّنات الراتب", options="Amy Contract Line", reqd=True),
    CB("cb_t"),
    F("basic_salary", "Currency", "Basic Salary", "الراتب الأساسي", read_only=True),
    F("total_salary", "Currency", "Total Monthly Salary", "إجمالي الراتب الشهري", read_only=True),
    F("sb_more", "Section Break"),
    F("attachment", "Attach", "Signed Contract", "العقد الموقّع"),
    F("notes", "Small Text", "Notes", "ملاحظات"),
    F("approved_by", "Link", "Activated By", "فُعّل بواسطة", options="User", read_only=True),
], autoname="AEC-.YY.-.#####", naming_rule="Expression (old style)", title_field="employee_name", roles=HR_MANAGERS)

# --- Deductions & additions --------------------------------------------------------------------
add("Amy Employee Advance", "سلفة موظف", [
    *emp_block(),
    F("amount", "Currency", "Advance Amount", "مبلغ السلفة", reqd=True, in_list_view=True),
    F("request_date", "Date", "Date", "التاريخ", default="Today", reqd=True),
    CB("cb1"),
    F("installments", "Int", "Number of Installments", "عدد الأقساط", reqd=True, default="1"),
    F("first_deduction", "Date", "First Deduction Month", "شهر أول قسط", reqd=True,
      desc="Any date in the month of the first installment", desc_ar="أي تاريخ في شهر أول قسط"),
    F("installment_amount", "Currency", "Installment", "القسط", read_only=True, in_list_view=True),
    status_field(["Pending", "Approved", "Repaying", "Closed", "Rejected", "Cancelled"], "Pending"),
    F("sb_t", "Section Break", "Repayment", "السداد"),
    F("recovered", "Currency", "Recovered", "المستردّ", read_only=True, no_copy=True),
    F("outstanding", "Currency", "Outstanding", "المتبقي", read_only=True, no_copy=True, in_list_view=True),
    CB("cb2"),
    F("reason", "Small Text", "Reason", "السبب"),
    F("approved_by", "Link", "Reviewed By", "تمت المراجعة بواسطة", options="User", read_only=True),
], autoname="AEA-.YY.-.#####", naming_rule="Expression (old style)", title_field="employee_name", roles=HR_MANAGERS)

add("Amy Penalty", "جزاء", [
    *emp_block(),
    F("date", "Date", "Date", "التاريخ", reqd=True, default="Today", in_list_view=True),
    F("penalty_type", "Select", "Penalty", "نوع الجزاء", options="Warning\nDays Deduction\nFixed Amount",
      reqd=True, default="Days Deduction", in_list_view=True),
    CB("cb1"),
    F("days", "Float", "Days to Deduct", "أيام الخصم", depends_on="eval:doc.penalty_type=='Days Deduction'"),
    F("amount", "Currency", "Amount", "المبلغ", depends_on="eval:doc.penalty_type=='Fixed Amount'"),
    status_field(["Pending", "Approved", "Rejected"], "Pending"),
    SB("sb"),
    F("reason", "Small Text", "Reason", "السبب", reqd=True),
    F("applied_in_slip", "Link", "Deducted In Slip", "خُصم في القسيمة", options="Amy Salary Slip",
      read_only=True, no_copy=True),
    F("approved_by", "Link", "Reviewed By", "تمت المراجعة بواسطة", options="User", read_only=True),
], autoname="APN-.YY.-.#####", naming_rule="Expression (old style)", title_field="employee_name", roles=HR_MANAGERS)

add("Amy Additional Salary", "راتب إضافي", [
    *emp_block(),
    F("component", "Link", "Component", "المكوّن", options="Amy Salary Component", reqd=True, in_list_view=True),
    F("amount", "Currency", "Amount", "المبلغ", reqd=True, in_list_view=True),
    CB("cb1"),
    F("payroll_date", "Date", "Payroll Month", "شهر الراتب", reqd=True, in_list_view=True,
      desc="Any date in the month it should be paid / deducted", desc_ar="أي تاريخ في شهر الصرف / الخصم"),
    status_field(["Pending", "Approved", "Rejected"], "Approved"),
    SB("sb"),
    F("reason", "Small Text", "Reason", "السبب"),
    F("applied_in_slip", "Link", "Applied In Slip", "طُبّق في القسيمة", options="Amy Salary Slip",
      read_only=True, no_copy=True),
], autoname="AAS-.YY.-.#####", naming_rule="Expression (old style)", title_field="employee_name", roles=HR_MANAGERS)

# --- Payroll -----------------------------------------------------------------------------------------
add("Amy Salary Slip Line", "سطر قسيمة راتب", [
    F("component", "Data", "Component", "المكوّن", reqd=True, in_list_view=True),
    F("type", "Select", "Type", "النوع", options="Earning\nDeduction", reqd=True, in_list_view=True),
    F("amount", "Currency", "Amount", "المبلغ", reqd=True, in_list_view=True),
    F("statistical", "Check", "Statistical", "إحصائي", default="0"),
    F("category", "Data", "Category", "التصنيف", hidden=True),
    F("reference_name", "Data", "Reference", "المرجع", hidden=True),
    F("note", "Data", "Note", "ملاحظة", in_list_view=True),
], istable=True)

add("Amy Salary Slip", "قسيمة راتب", [
    *emp_block(),
    F("designation", "Link", "Designation", "المسمى الوظيفي", options="Amy Designation", read_only=True,
      fetch_from="employee.designation"),
    F("payroll_run", "Link", "Payroll Run", "تشغيل الرواتب", options="Amy Payroll Run", read_only=True,
      in_standard_filter=True),
    CB("cb1"),
    F("start_date", "Date", "From", "من", reqd=True, in_list_view=True),
    F("end_date", "Date", "To", "إلى", reqd=True, in_list_view=True),
    status_field(["Draft", "Approved", "Paid", "Cancelled"], "Draft"),
    F("sb_att", "Section Break", "Attendance Summary", "ملخص الحضور"),
    F("employed_days", "Int", "Days Employed", "أيام الخدمة في الفترة", read_only=True),
    F("absent_days", "Float", "Absent Days", "أيام الغياب", read_only=True),
    F("unpaid_leave_days", "Float", "Unpaid Leave Days", "أيام الإجازة بدون أجر", read_only=True),
    CB("cb_att"),
    F("late_minutes", "Int", "Late Minutes", "دقائق التأخير", read_only=True),
    F("early_leave_minutes", "Int", "Early-leave Minutes", "دقائق الانصراف المبكر", read_only=True),
    F("overtime_minutes", "Int", "Overtime (min)", "العمل الإضافي (دقيقة)", read_only=True),
    F("sb_lines", "Section Break", "Earnings & Deductions", "الاستحقاقات والاستقطاعات"),
    F("lines", "Table", "Lines", "السطور", options="Amy Salary Slip Line", reqd=True),
    F("sb_tot", "Section Break", "Totals", "الإجماليات"),
    F("gross_pay", "Currency", "Gross Pay", "إجمالي الاستحقاق", read_only=True),
    F("total_deductions", "Currency", "Total Deductions", "إجمالي الاستقطاع", read_only=True),
    CB("cb_tot"),
    F("net_pay", "Currency", "Net Pay", "صافي الراتب", read_only=True, in_list_view=True, bold=True),
    F("employer_gosi", "Currency", "Employer Insurance Share", "حصة صاحب العمل في التأمينات", read_only=True),
    F("sb_bank", "Section Break", "Payment", "الدفع"),
    F("bank_name", "Data", "Bank", "البنك", read_only=True),
    F("iban", "Data", "IBAN", "الآيبان", read_only=True),
    CB("cb_bank"),
    F("warnings", "Small Text", "Warnings", "تنبيهات", read_only=True),
    F("adjustment_refs", "Long Text", "Adjustment References", "مراجع التسويات", hidden=True, read_only=True,
      no_copy=True),
], autoname="ASS-.YY.MM.-.#####", naming_rule="Expression (old style)", title_field="employee_name",
    sort_field="start_date", roles=HR_MANAGERS)

add("Amy Payroll Run", "تشغيل رواتب", [
    F("title", "Data", "Title", "العنوان", read_only=True, in_list_view=True),
    F("year", "Int", "Year", "السنة", reqd=True, in_list_view=True),
    F("month", "Select", "Month", "الشهر", options=MONTHS, reqd=True, in_list_view=True),
    CB("cb1"),
    F("start_date", "Date", "From", "من", read_only=True),
    F("end_date", "Date", "To", "إلى", read_only=True),
    status_field(["Draft", "Slips Generated", "Approved", "Paid", "Cancelled"], "Draft", read_only=True),
    F("sb_f", "Section Break", "Scope", "النطاق"),
    F("department", "Link", "Department (optional)", "الإدارة (اختياري)", options="Amy Department"),
    CB("cb_f"),
    F("payment_date", "Date", "Payment Date", "تاريخ الصرف"),
    F("sb_t", "Section Break", "Totals", "الإجماليات"),
    F("employees_count", "Int", "Employees", "عدد الموظفين", read_only=True),
    F("total_gross", "Currency", "Total Gross", "إجمالي الاستحقاق", read_only=True),
    F("total_deductions", "Currency", "Total Deductions", "إجمالي الاستقطاع", read_only=True),
    CB("cb_t"),
    F("total_net", "Currency", "Total Net", "إجمالي الصافي", read_only=True),
    F("total_employer_gosi", "Currency", "Employer Insurance", "تأمينات صاحب العمل", read_only=True),
    F("sb_acc", "Section Break", "Accounting", "المحاسبة"),
    F("accrual_entry", "Data", "Accrual Journal Entry", "قيد الاستحقاق", read_only=True, no_copy=True),
    CB("cb_acc"),
    F("payment_entry", "Data", "Payment Journal Entry", "قيد الدفع", read_only=True, no_copy=True),
    F("notes", "Small Text", "Notes", "ملاحظات"),
], autoname="APR-.{year}.-.{month}.-.##", naming_rule="Expression (old style)", title_field="title",
    sort_field="start_date", roles=HR_MANAGERS)

# --- End of service ----------------------------------------------------------------------------------
add("Amy End of Service", "نهاية خدمة", [
    *emp_block(),
    F("reason", "Select", "Reason", "السبب", reqd=True, in_list_view=True,
      options="Termination / Contract End\nResignation\nDismissal (Art. 80)\nRetirement / Force Majeure / Special Case"),
    CB("cb1"),
    F("joining_date", "Date", "Joining Date", "تاريخ المباشرة", reqd=True),
    F("last_working_date", "Date", "Last Working Day", "آخر يوم عمل", reqd=True, in_list_view=True),
    F("service_days", "Int", "Service Days", "أيام الخدمة", read_only=True),
    F("service_years", "Float", "Service Years", "سنوات الخدمة", read_only=True, precision="2"),
    F("sb_wage", "Section Break", "Last Wage", "آخر أجر"),
    F("last_wage", "Currency", "Monthly Wage for the Award", "الأجر الشهري لحساب المكافأة", reqd=True,
      desc="Basic + housing + transport + fixed allowances. Filled from the active contract",
      desc_ar="الأساسي + السكن + النقل + البدلات الثابتة. يُملأ من العقد الساري"),
    F("sb_calc", "Section Break", "Award", "المكافأة"),
    F("full_award", "Currency", "Full Award", "المكافأة الكاملة", read_only=True),
    F("applicable_fraction", "Float", "Applicable Fraction", "النسبة المستحقة", read_only=True, precision="4"),
    CB("cb_calc"),
    F("eos_amount", "Currency", "End of Service Award", "مكافأة نهاية الخدمة", read_only=True, bold=True),
    F("sb_other", "Section Break", "Other Dues & Deductions", "مستحقات واستقطاعات أخرى"),
    F("unused_leave_days", "Float", "Unused Leave Days", "أيام الإجازة غير المستخدمة"),
    F("leave_encashment", "Currency", "Leave Encashment", "بدل الإجازة", read_only=True),
    F("other_dues", "Currency", "Other Dues", "مستحقات أخرى"),
    CB("cb_other"),
    F("outstanding_advances", "Currency", "Outstanding Advances", "السلف المتبقية"),
    F("other_deductions", "Currency", "Other Deductions", "استقطاعات أخرى"),
    F("net_settlement", "Currency", "Net Settlement", "صافي التسوية", read_only=True, in_list_view=True, bold=True),
    F("sb_status", "Section Break", "Status", "الحالة"),
    status_field(["Draft", "Approved", "Paid"], "Draft"),
    F("terminate_employee", "Check", "End the Employee's Service on Approval", "إنهاء خدمة الموظف عند الاعتماد",
      default="1"),
    CB("cb_status"),
    F("calculation_notes", "Small Text", "Calculation Notes", "ملاحظات الحساب", read_only=True),
    F("approved_by", "Link", "Approved By", "اعتمد بواسطة", options="User", read_only=True),
], autoname="AEOS-.YYYY.-.#####", naming_rule="Expression (old style)", title_field="employee_name",
    roles=HR_MANAGERS)

# --- Recruitment -----------------------------------------------------------------------------------------
add("Amy Job Opening", "وظيفة شاغرة", [
    F("title", "Data", "Job Title", "المسمى", reqd=True, in_list_view=True),
    F("department", "Link", "Department", "الإدارة", options="Amy Department", in_standard_filter=True),
    F("designation", "Link", "Designation", "المسمى الوظيفي", options="Amy Designation"),
    CB("cb1"),
    F("positions", "Int", "Positions", "عدد الوظائف", default="1", in_list_view=True),
    status_field(["Open", "On Hold", "Closed"], "Open"),
    F("opened_on", "Date", "Opened On", "تاريخ الفتح", default="Today"),
    F("closing_date", "Date", "Closing Date", "تاريخ الإغلاق"),
    SB("sb", "Description", "الوصف"),
    F("description", "Text Editor", "Job Description", "الوصف الوظيفي"),
], autoname="AJO-.#####", naming_rule="Expression (old style)", title_field="title")

add("Amy Job Applicant", "متقدم لوظيفة", [
    F("applicant_name", "Data", "Applicant Name", "اسم المتقدم", reqd=True, in_list_view=True),
    F("job_opening", "Link", "Job Opening", "الوظيفة", options="Amy Job Opening", reqd=True, in_list_view=True,
      in_standard_filter=True),
    F("email", "Data", "Email", "البريد الإلكتروني", options="Email"),
    F("phone", "Data", "Phone", "الجوال", options="Phone"),
    CB("cb1"),
    status_field(["Applied", "Screening", "Interview", "Offer", "Hired", "Rejected"], "Applied"),
    F("source", "Data", "Source", "المصدر"),
    F("expected_salary", "Currency", "Expected Salary", "الراتب المتوقع"),
    F("resume", "Attach", "CV", "السيرة الذاتية"),
    F("sb_int", "Section Break", "Interview", "المقابلة"),
    F("interview_date", "Date", "Interview Date", "تاريخ المقابلة"),
    F("rating", "Int", "Rating (1-5)", "التقييم (1-5)"),
    CB("cb_int"),
    F("employee", "Link", "Employee", "الموظف", options="Amy Employee", read_only=True, no_copy=True),
    F("interview_notes", "Small Text", "Interview Notes", "ملاحظات المقابلة"),
], autoname="AJA-.#####", naming_rule="Expression (old style)", title_field="applicant_name")

# --- Appraisal ------------------------------------------------------------------------------------------------
add("Amy Appraisal Goal", "هدف تقييم", [
    F("goal", "Data", "Goal / KPI", "الهدف / المؤشر", reqd=True, in_list_view=True),
    F("weight", "Percent", "Weight %", "الوزن %", reqd=True, in_list_view=True),
    F("score", "Float", "Score (0-5)", "الدرجة (0-5)", in_list_view=True),
    F("comment", "Data", "Comment", "تعليق"),
], istable=True)

add("Amy Performance Appraisal", "تقييم أداء", [
    *emp_block(),
    F("period_from", "Date", "Period From", "الفترة من", reqd=True),
    F("period_to", "Date", "Period To", "الفترة إلى", reqd=True),
    CB("cb1"),
    F("reviewer", "Link", "Reviewer", "المقيّم", options="Amy Employee"),
    status_field(["Draft", "Submitted", "Acknowledged"], "Draft"),
    F("goals", "Table", "Goals", "الأهداف", options="Amy Appraisal Goal", reqd=True),
    F("sb_res", "Section Break", "Result", "النتيجة"),
    F("total_score", "Float", "Weighted Score (0-5)", "الدرجة المرجحة (0-5)", read_only=True, precision="2",
      in_list_view=True),
    F("rating", "Select", "Rating", "التقدير",
      options="\nOutstanding\nExceeds Expectations\nMeets Expectations\nNeeds Improvement", read_only=True,
      in_list_view=True),
    CB("cb_res"),
    F("strengths", "Small Text", "Strengths", "نقاط القوة"),
    F("improvements", "Small Text", "Areas to Improve", "نقاط التحسين"),
], autoname="APA-.YY.-.#####", naming_rule="Expression (old style)", title_field="employee_name", roles=HR_MANAGERS)
