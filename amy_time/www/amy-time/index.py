import frappe

import amy_time

no_cache = 1
sitemap = 0


def get_context(context):
	context.no_cache = 1
	context.version = amy_time.__version__
	context.portal_title = frappe.db.get_single_value("Amy Time Settings", "portal_title") or "Amy Time"
	try:
		context.csrf_token = frappe.sessions.get_csrf_token()
	except Exception:
		context.csrf_token = ""
	return context
