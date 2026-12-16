import frappe

import amy_time
from amy_time.admin_api import ADMIN_ROLES

no_cache = 1
sitemap = 0


def get_context(context):
	context.no_cache = 1
	context.version = amy_time.__version__
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=/amy-hr"
		raise frappe.Redirect
	if not (ADMIN_ROLES & set(frappe.get_roles())):
		frappe.throw(frappe._("You are not permitted to use the HR screen."), frappe.PermissionError)
	context.csrf_token = frappe.sessions.get_csrf_token()
	context.portal_title = "Amy HR"
	context.user_lang = (frappe.db.get_value("User", frappe.session.user, "language") or "ar")[:2]
	return context
