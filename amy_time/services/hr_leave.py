"""Leave balances, day counting and request rules (Frappe-bound; maths in `leave.py`)."""

from __future__ import annotations

from datetime import date

import frappe
from frappe import _
from frappe.utils import add_days, add_years, cint, flt, getdate, today

from amy_time.services import leave as rules
from amy_time.utils import WEEKDAYS, get_hr_settings

PENDING_OR_APPROVED = ["Pending", "Approved"]


# ---------------------------------------------------------------------------
# ledger
# ---------------------------------------------------------------------------
def balance(employee: str, leave_type: str, on_date=None) -> float:
	# plain SQL: aggregate strings in get_all("fields") are rejected by Frappe v16
	sql = "select coalesce(sum(days), 0) from `tabAmy Leave Ledger Entry` where employee = %s and leave_type = %s"
	values = [employee, leave_type]
	if on_date:
		sql += " and posting_date <= %s"
		values.append(getdate(on_date))
	return flt(frappe.db.sql(sql, values)[0][0])


def post_entry(employee, leave_type, days, entry_type, posting_date=None, reference=None, remarks=None):
	"""Add one ledger row; (reference_doctype, reference_name) pairs stay unique per entry_type."""
	ref_dt, ref_name = reference or (None, None)
	if ref_name and frappe.db.exists(
		"Amy Leave Ledger Entry",
		{"reference_doctype": ref_dt, "reference_name": ref_name, "entry_type": entry_type, "leave_type": leave_type},
	):
		return None
	doc = frappe.get_doc(
		{
			"doctype": "Amy Leave Ledger Entry",
			"employee": employee,
			"leave_type": leave_type,
			"posting_date": getdate(posting_date or today()),
			"days": flt(days),
			"entry_type": entry_type,
			"reference_doctype": ref_dt,
			"reference_name": ref_name,
			"remarks": remarks,
		}
	)
	doc.insert(ignore_permissions=True)
	return doc.name


def remove_entries(reference_doctype: str, reference_name: str, entry_type: str | None = None) -> None:
	filters = {"reference_doctype": reference_doctype, "reference_name": reference_name}
	if entry_type:
		filters["entry_type"] = entry_type
	for name in frappe.get_all("Amy Leave Ledger Entry", filters=filters, pluck="name"):
		frappe.delete_doc("Amy Leave Ledger Entry", name, ignore_permissions=True, force=True)


# ---------------------------------------------------------------------------
# calendar helpers
# ---------------------------------------------------------------------------
def off_weekdays(employee: str) -> set[int]:
	"""Weekly days off from the employee's shift plan (Monday = 0)."""
	plan_name = frappe.db.get_value("Amy Employee", employee, "shift_plan") or frappe.db.get_single_value(
		"Amy Time Settings", "default_shift_plan"
	)
	if not plan_name or not frappe.db.exists("Amy Shift Plan", plan_name):
		return set()
	plan = frappe.get_cached_doc("Amy Shift Plan", plan_name)
	if not plan.days:
		return set()
	listed = {r.weekday: cint(r.is_off) for r in plan.days}
	return {i for i, name in enumerate(WEEKDAYS) if name not in listed or listed[name]}


def holiday_dates(employee: str, start: date, end: date) -> set[date]:
	name = frappe.db.get_value("Amy Employee", employee, "holiday_list") or get_hr_settings().default_holiday_list
	if not name:
		return set()
	rows = frappe.get_all(
		"Amy Holiday",
		filters={"parent": name, "parenttype": "Amy Holiday List", "holiday_date": ["between", [start, end]]},
		pluck="holiday_date",
		parent_doctype="Amy Holiday List",
	)
	return {getdate(r) for r in rows}


def charged_days(employee: str, leave_type, start, end) -> float:
	start, end = getdate(start), getdate(end)
	return rules.count_leave_days(
		start, end, off_weekdays(employee), holiday_dates(employee, start, end),
		include_holidays=bool(cint(leave_type.include_holidays)),
	)


def years_of_service(employee: str, on_date=None) -> float:
	joined = frappe.db.get_value("Amy Employee", employee, "date_of_joining")
	if not joined:
		return 0.0
	return max((getdate(on_date or today()) - getdate(joined)).days + 1, 0) / 365.0


def _tiers(leave_type) -> list[rules.Tier]:
	return [rules.Tier(cint(t.from_day), cint(t.to_day), flt(t.pay_percent)) for t in leave_type.tiers or []]


def used_days_before(employee: str, leave_type: str, before: date, exclude: str | None = None) -> float:
	"""Days of this type already approved in the calendar year of `before`, up to `before`."""
	year_start = date(before.year, 1, 1)
	filters = {
		"employee": employee, "leave_type": leave_type, "status": "Approved",
		"from_date": ["<", before], "to_date": [">=", year_start],
	}
	if exclude:
		filters["name"] = ["!=", exclude]
	return sum(flt(d) for d in frappe.get_all("Amy Leave Request", filters=filters, pluck="days"))


def unpaid_equivalent_in_period(employee: str, start: date, end: date) -> float:
	"""Salary days lost to unpaid / part-paid approved leave inside [start, end]."""
	lost = 0.0
	requests = frappe.get_all(
		"Amy Leave Request",
		filters={"employee": employee, "status": "Approved", "from_date": ["<=", end], "to_date": [">=", start]},
		fields=["name", "leave_type", "from_date", "to_date"],
	)
	for req in requests:
		lt = frappe.get_cached_doc("Amy Leave Type", req.leave_type)
		tiers = _tiers(lt)
		if not tiers and flt(lt.pay_percent) >= 100:
			continue
		first, last = max(getdate(req.from_date), start), min(getdate(req.to_date), end)
		days_in_period = charged_days(employee, lt, first, last)
		prior = used_days_before(employee, req.leave_type, first, exclude=req.name)
		lost += rules.unpaid_equivalent(rules.pay_split(prior, days_in_period, tiers, flt(lt.pay_percent)))
	return lost


# ---------------------------------------------------------------------------
# request validation / posting
# ---------------------------------------------------------------------------
def prepare_request(doc) -> None:
	"""Fill day counts and enforce the leave-type rules. Called from validate()."""
	lt = frappe.get_cached_doc("Amy Leave Type", doc.leave_type)
	emp = frappe.db.get_value("Amy Employee", doc.employee, ["gender", "is_saudi"], as_dict=True)
	if not cint(lt.is_active):
		frappe.throw(_("Leave type {0} is not active.").format(lt.name))
	if lt.gender in ("Male", "Female") and emp.gender and emp.gender != lt.gender:
		frappe.throw(_("{0} is only available for {1} employees.").format(lt.name, _(lt.gender)))
	doc.days = charged_days(doc.employee, lt, doc.from_date, doc.to_date)
	if doc.days <= 0:
		frappe.throw(_("The selected dates are all days off or holidays: nothing to take."))

	active = doc.status in PENDING_OR_APPROVED
	other = [doc.name] if doc.name else []

	if cint(lt.once_in_tenure) and active:
		clash = frappe.db.exists(
			"Amy Leave Request",
			{"employee": doc.employee, "leave_type": lt.name, "status": ["in", PENDING_OR_APPROVED],
			 "name": ["not in", other or [""]]},
		)
		if clash:
			frappe.throw(_("{0} can be granted only once during employment.").format(lt.name))

	if cint(lt.requires_attachment) and active and not doc.attachment:
		frappe.throw(_("{0} requires a supporting document.").format(lt.name))

	if cint(lt.is_balance_based):
		# a request that is already approved has its own days posted: add them back
		own = 0.0
		if doc.name and not doc.is_new():
			own = sum(flt(d) for d in frappe.get_all(
				"Amy Leave Ledger Entry",
				filters={"reference_doctype": "Amy Leave Request", "reference_name": doc.name},
				pluck="days"))
		doc.balance_before = balance(doc.employee, lt.name) - own
		reserved = sum(
			flt(d) for d in frappe.get_all(
				"Amy Leave Request",
				filters={"employee": doc.employee, "leave_type": lt.name, "status": "Pending",
						 "name": ["not in", other or [""]]},
				pluck="days",
			)
		)
		available = doc.balance_before - reserved
		if active and not cint(lt.allow_negative) and doc.days > available + 1e-9:
			frappe.throw(
				_("Not enough {0} balance: available {1}, requested {2}.").format(
					lt.name, round(available, 2), doc.days
				)
			)
	else:
		doc.balance_before = 0

	if flt(lt.max_days_per_year) and active:
		year = getdate(doc.from_date).year
		used = sum(
			flt(d) for d in frappe.get_all(
				"Amy Leave Request",
				filters={"employee": doc.employee, "leave_type": lt.name, "status": ["in", PENDING_OR_APPROVED],
						 "from_date": ["between", [date(year, 1, 1), date(year, 12, 31)]],
						 "name": ["not in", other or [""]]},
				pluck="days",
			)
		)
		if used + doc.days > flt(lt.max_days_per_year) + 1e-9:
			frappe.throw(
				_("{0} is limited to {1} days a year; already used or requested: {2}.").format(
					lt.name, lt.max_days_per_year, used
				)
			)

	tiers = _tiers(lt)
	prior = used_days_before(doc.employee, lt.name, getdate(doc.from_date), exclude=doc.name)
	doc.unpaid_equivalent_days = rules.unpaid_equivalent(
		rules.pay_split(prior, doc.days, tiers, flt(lt.pay_percent))
	)

	if cint(doc.needs_visa):
		if emp.is_saudi:
			frappe.throw(_("Exit / re-entry visas apply to non-Saudi employees only."))
		if not doc.visa_type:
			frappe.throw(_("Choose the visa type: Single or Multiple."))
		span = (getdate(doc.to_date) - getdate(doc.from_date)).days + 1
		doc.visa_months, doc.visa_fee = rules.exit_reentry_visa_fee(
			span, doc.visa_type, 1 + max(cint(doc.family_members), 0)
		)
	else:
		doc.visa_months = doc.visa_fee = 0


def on_request_saved(doc, before_status: str | None) -> None:
	"""Keep the ledger in step with the request status."""
	lt = frappe.get_cached_doc("Amy Leave Type", doc.leave_type)
	if cint(lt.is_balance_based):
		ref = ("Amy Leave Request", doc.name)
		if doc.status == "Approved":
			remove_entries(*ref)
			post_entry(doc.employee, lt.name, -flt(doc.days), "Leave", doc.from_date, ref,
					   _("Leave {0}").format(doc.name))
		else:
			remove_entries(*ref)
	if doc.status == "Approved" and before_status != "Approved" and cint(doc.needs_visa) \
			and doc.visa_paid_by == "Employee" and flt(doc.visa_fee):
		_charge_visa(doc)


def _charge_visa(doc) -> None:
	from amy_time.services import hr_payroll

	component = hr_payroll.ensure_component("Exit / Re-entry Visa Fee", "Deduction")
	frappe.get_doc(
		{
			"doctype": "Amy Additional Salary", "employee": doc.employee, "component": component,
			"amount": flt(doc.visa_fee), "payroll_date": add_days(doc.from_date, -1), "status": "Approved",
			"reason": _("Exit / re-entry visa fee for leave {0}").format(doc.name),
		}
	).insert(ignore_permissions=True)


def on_request_deleted(doc) -> None:
	remove_entries("Amy Leave Request", doc.name)


# ---------------------------------------------------------------------------
# automatic annual allocation
# ---------------------------------------------------------------------------
def anniversary_period(joined: date, on_date: date) -> tuple[date, date, int]:
	"""The leave year (joining anniversary to the day before the next) containing `on_date`,
	plus the number of completed service years at its start."""
	years = on_date.year - joined.year
	start = getdate(add_years(joined, years))
	if start > on_date:
		years -= 1
		start = getdate(add_years(joined, years))
	return start, getdate(add_days(add_years(joined, years + 1), -1)), years


def ensure_annual_allocation(employee: str, on_date=None) -> str | None:
	"""Create the allocation for the current leave year if missing. Returns its name."""
	settings = get_hr_settings()
	if not cint(settings.auto_allocate_leave) or not settings.annual_leave_type:
		return None
	emp = frappe.db.get_value(
		"Amy Employee", employee, ["date_of_joining", "employment_status", "status"], as_dict=True
	)
	if not emp or not emp.date_of_joining or emp.employment_status == "Terminated":
		return None
	on_date = getdate(on_date or today())
	if getdate(emp.date_of_joining) > on_date:
		return None
	start, end, completed_years = anniversary_period(getdate(emp.date_of_joining), on_date)
	lt = settings.annual_leave_type
	exists = frappe.db.exists(
		"Amy Leave Allocation",
		{"employee": employee, "leave_type": lt, "status": "Active", "source": "Automatic",
		 "from_date": start},
	)
	if exists:
		return exists
	entitlement = rules.annual_entitlement(
		float(completed_years), flt(settings.annual_days_short), flt(settings.annual_days_long),
		flt(settings.annual_threshold_years),
	)
	lt_doc = frappe.get_cached_doc("Amy Leave Type", lt)
	if not cint(lt_doc.carry_forward):
		expire_balance(employee, lt, start)
	alloc = frappe.get_doc(
		{"doctype": "Amy Leave Allocation", "employee": employee, "leave_type": lt, "from_date": start,
		 "to_date": end, "days": entitlement, "source": "Automatic", "status": "Active",
		 "remarks": _("Annual entitlement {0} - {1}").format(start, end)}
	)
	alloc.insert(ignore_permissions=True)
	return alloc.name


def expire_balance(employee: str, leave_type: str, on_date: date) -> None:
	left = balance(employee, leave_type, add_days(on_date, -1))
	if left > 0:
		post_entry(employee, leave_type, -left, "Expiry", on_date,
				   ("Amy Employee", f"{employee}:{on_date}"), _("Unused balance expired"))


def post_opening_balance(employee_doc) -> None:
	"""Post the one-off opening balance typed on the employee file."""
	days = flt(employee_doc.opening_leave_days)
	if not days or cint(employee_doc.opening_leave_posted):
		return
	settings = get_hr_settings()
	if not settings.annual_leave_type:
		return
	post_entry(employee_doc.name, settings.annual_leave_type, days, "Adjustment", today(),
			   ("Amy Employee", f"{employee_doc.name}:opening"), _("Opening balance"))
	frappe.db.set_value("Amy Employee", employee_doc.name, "opening_leave_posted", 1, update_modified=False)
	employee_doc.opening_leave_posted = 1
