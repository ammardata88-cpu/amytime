// Drives public/js/portal.js in jsdom against a scripted fake server.
//   cd dev/smoke && npm install && node smoke.js
const fs = require("fs");
const path = require("path");
const { JSDOM } = require("jsdom");

const PORTAL = path.join(__dirname, "..", "..", "amy_time", "public", "js", "portal.js");
const calls = [];
const server = {
	me: () => ({ ok: true, employee: { name: "AME-00001", full_name: "Test Employee", username: "t1", employee_no: "7", department: "Ops", designation: "Eng", face_status: "Enrolled" },
		settings: { portal_title: "Amy Time", face_required: 0, location_required: 0, device_binding: 0, punch_method: "device" },
		server_time: "2026-10-11 09:00:00", today: { attendance_date: "2026-10-11", next_log_type: "IN", shift: { is_off: false, start: "08:00:00", end: "16:00:00" }, record: null, punches: [] } }),
	my_leave: () => ({ ok: true, types: [
		{ name: "Annual Leave", requires_attachment: 0, balance_based: 1, balance: 21 },
		{ name: "Sick Leave", requires_attachment: 1, balance_based: 0 },
	] }),
	my_payslips: () => ({ ok: true, payslips: [{ name: "ASS-2609-00001", start_date: "2026-09-01", end_date: "2026-09-30", gross_pay: 9250, total_deductions: 853.13, net_pay: 8396.87, status: "Paid" }] }),
	my_payslip: () => ({ ok: true, payslip: { name: "ASS-2609-00001", start_date: "2026-09-01", end_date: "2026-09-30", net_pay: 8396.87, status: "Paid" },
		lines: [{ component: "Basic Salary", type: "Earning", amount: 7000 }, { component: "Housing Allowance", type: "Earning", amount: 1750 }, { component: "Social Insurance (Employee Share)", type: "Deduction", amount: 853.13 }] }),
	my_requests: () => ({ ok: true, requests: [] }),
	notifications: () => ({ ok: true, notifications: [] }),
	my_records: () => ({ ok: true, records: [], summary: {} }),
	submit_request: () => ({ ok: true, name: "AML-1", status: "Pending" }),
};

const dom = new JSDOM('<!DOCTYPE html><html lang="ar" dir="rtl"><body><div id="app"></div></body></html>', { runScripts: "outside-only", pretendToBeVisual: true, url: "https://hr.example.com/amy-time" });
const { window } = dom;
window.AMY = { csrf: "x", title: "Amy Time", assets: "/assets/amy_time" };
window.localStorage.setItem("amy_token", "tok");
window.localStorage.setItem("amy_lang", "ar");
window.fetch = async (url, opts) => {
	const method = String(url).split(".").pop();
	calls.push({ method, body: opts && opts.body ? JSON.parse(opts.body) : {} });
	const fn = server[method];
	return { status: fn ? 200 : 404, json: async () => ({ message: fn ? fn() : { ok: false, error: "nope" } }) };
};
window.eval(fs.readFileSync(PORTAL, "utf8"));

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function until(fn, what, ms = 3000) {
	const t0 = Date.now();
	while (Date.now() - t0 < ms) { try { const v = fn(); if (v) return v; } catch (e) { /* retry */ } await sleep(25); }
	throw new Error("timeout waiting for " + what);
}
let failed = 0;
const check = (ok, name) => { console.log(`${ok ? "ok  " : "FAIL"}: ${name}`); if (!ok) failed++; };
const $ = (s) => window.document.querySelector(s);
const $$ = (s) => [...window.document.querySelectorAll(s)];
const text = () => window.document.body.textContent;
const tab = (label) => $$("nav.bar button").find((b) => b.textContent.includes(label));

(async () => {
	await until(() => $("nav.bar"), "app shell");
	check($$("nav.bar button").length === 6, "six tabs including pay");
	tab("راتبي").click();
	await until(() => text().includes("قسائم الراتب"), "pay screen");
	check(text().includes("الإجازة السنوية") && text().includes("21"), "annual leave balance shown");
	check(!text().includes("الإجازة المرضية"), "non-balance types are not listed as balances");
	const row = await until(() => $$("li").find((l) => l.textContent.includes("2026-09")), "payslip row");
	check(row.textContent.includes("مدفوع"), "payslip status chip translated");
	row.click();
	await until(() => $(".overlay"), "payslip sheet");
	check(text().includes("الراتب الأساسي") && text().includes("بدل السكن"), "component names translated");
	check(text().includes("8,396.87") || text().includes("٨٬٣٩٦٫٨٧"), "net pay formatted");
	$(".overlay .btn.ghost").click();
	check(!$(".overlay"), "sheet closes");

	tab("الطلبات").click();
	await until(() => $("form select"), "request form");
	const sel = $$("form select").find((s) => [...s.options].some((o) => o.value === "Sick Leave"));
	check(!!sel, "leave types come from the server");
	check([...sel.options].find((o) => o.value === "Annual Leave").textContent.includes("21"), "balance shown in the option");
	const fileLabel = () => $$("form label.f").find((l) => l.querySelector('input[type="file"]'));
	check(fileLabel().hidden === true, "no attachment field for annual leave");
	sel.value = "Sick Leave"; sel.dispatchEvent(new window.Event("change"));
	check(fileLabel().hidden === false, "attachment field appears for sick leave");
	sel.value = "Annual Leave"; sel.dispatchEvent(new window.Event("change"));
	check(fileLabel().hidden === true, "attachment field hides again");
	$("form").dispatchEvent(new window.Event("submit", { cancelable: true, bubbles: true }));
	await until(() => calls.some((c) => c.method === "submit_request"), "submit call");
	const sent = calls.find((c) => c.method === "submit_request").body;
	check(sent.request_type === "leave" && sent.leave_type === "Annual Leave" && !("attachment" in sent), "leave request payload");

	tab("راتبي").click();
	await until(() => text().includes("قسائم الراتب"), "pay screen again");
	check(calls.filter((c) => c.method === "my_leave").length >= 2, "leave list reloaded after a request");

	console.log(failed ? `\n${failed} FAILED` : "\nALL OK");
	process.exit(failed ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
