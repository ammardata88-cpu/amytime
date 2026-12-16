app_name = "amy_time"
app_title = "Amy Time"
app_publisher = "Amy Tech"
app_description = "Attendance (face + GPS), leave, payroll and HR for Frappe / ERPNext"
app_email = ""
app_license = "mit"

# Works on Frappe / ERPNext v15 and v16. HRMS is optional: when it is installed every approved
# punch is mirrored to Employee Checkin.
required_apps = ["erpnext"]

# Shown in the Frappe apps switcher
add_to_apps_screen = [
	{
		"name": "amy_time",
		"logo": "/assets/amy_time/images/logo.png",
		"title": "Amy Time",
		"route": "/app/amy-time",
	}
]

before_install = "amy_time.install.before_install"
after_install = "amy_time.install.after_install"

scheduler_events = {
	"cron": {
		# keep today's records fresh (absences appear once a shift is over)
		"*/30 * * * *": ["amy_time.tasks.refresh_today"],
		# close yesterday just after midnight, including overnight shifts
		"10 0 * * *": ["amy_time.tasks.finalize_yesterday"],
		# HR: annual leave allocation, contract end, document-expiry alerts
		"30 1 * * *": ["amy_time.hr_tasks.daily"],
	}
}

# The employee portal at /amy-time is a plain website page, served to Guest users.
website_route_rules = []
