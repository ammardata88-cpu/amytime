/* Amy HR — external HR screen. Vanilla JS, no build step. All data goes through amy_time.admin_api,
   which applies Frappe permissions; this file only renders. Arabic first (RTL), English optional. */
(function () {
	"use strict";
	var CFG = window.AMYHR || {};
	var API = "/api/method/amy_time.admin_api.";
	var $app = document.getElementById("app");

	// ------------------------------------------------------------------ i18n (screen chrome only; field labels come translated from the server)
	var T = {
		ar: {
			dashboard: "لوحة التحكم", reports: "التقارير", newdoc: "جديد", save: "حفظ", del: "حذف", back: "رجوع",
			search: "بحث...", all: "الكل", run: "تشغيل", csv: "تصدير CSV", print: "طباعة", prev: "السابق", next: "التالي",
			page: "صفحة", of: "من", records: "سجل", loading: "جاري التحميل...", none: "لا توجد سجلات", saved: "تم الحفظ",
			deleted: "تم الحذف", confirm: "تأكيد", cancel: "إلغاء", ok: "موافق", signout: "تسجيل الخروج", yes: "نعم",
			no: "لا", addrow: "إضافة صف", remove: "حذف", upload: "رفع ملف", today: "حضور اليوم", pendingLeave: "طلبات إجازة معلّقة",
			related: "مرتبط", leaveBal: "أرصدة الإجازات", slips: "آخر القسائم", unsaved: "عندك تعديلات غير محفوظة. تخرج؟",
			sure: "متأكد؟", delq: "حذف السجل نهائيًا؟", error: "حدث خطأ", expired: "انتهت الجلسة، سجّل الدخول مرة أخرى",
			saveFirst: "احفظ التعديلات أولاً", newRec: "سجل جديد", result: "النتيجة", close: "إغلاق", open: "فتح",
			notSaved: "غير محفوظ", viewAll: "عرض الكل", quick: "اختصارات", noperm: "لا تملك صلاحية التعديل",
			created: "تم الإنشاء", failed: "فشل", rows: "صفوف", select: "اختر...", lang: "English", total: "الإجمالي",
		},
		en: {
			dashboard: "Dashboard", reports: "Reports", newdoc: "New", save: "Save", del: "Delete", back: "Back",
			search: "Search...", all: "All", run: "Run", csv: "Export CSV", print: "Print", prev: "Previous", next: "Next",
			page: "Page", of: "of", records: "records", loading: "Loading...", none: "No records", saved: "Saved",
			deleted: "Deleted", confirm: "Confirm", cancel: "Cancel", ok: "OK", signout: "Sign out", yes: "Yes",
			no: "No", addrow: "Add row", remove: "Remove", upload: "Upload file", today: "Today's attendance",
			pendingLeave: "Pending leave requests", related: "Related", leaveBal: "Leave balances", slips: "Latest payslips",
			unsaved: "You have unsaved changes. Leave anyway?", sure: "Are you sure?", delq: "Delete this record permanently?",
			error: "Something went wrong", expired: "Session expired, please sign in again", saveFirst: "Save your changes first",
			newRec: "New record", result: "Result", close: "Close", open: "Open", notSaved: "Not saved", viewAll: "View all",
			quick: "Shortcuts", noperm: "You do not have permission to edit", created: "Created", failed: "Failed",
			rows: "rows", select: "Select...", lang: "عربي", total: "Total",
		},
	};
	var S = {
		lang: "ar", boot: null, metas: {}, dirty: false, doc: null, meta: null, view: null, openGroups: {},
	};
	try { S.lang = localStorage.getItem("amyhr_lang") || "ar"; } catch (e) { /* storage may be blocked */ }
	if (S.lang !== "ar" && S.lang !== "en") S.lang = "ar";
	function t(k) { return (T[S.lang] && T[S.lang][k]) || T.en[k] || k; }

	// ------------------------------------------------------------------ tiny DOM helper
	function h(tag, attrs) {
		var el = document.createElement(tag);
		if (attrs) {
			Object.keys(attrs).forEach(function (k) {
				var v = attrs[k];
				if (v === null || v === undefined || v === false) return;
				if (k === "class") el.className = v;
				else if (k === "text") el.textContent = v;
				else if (k.slice(0, 2) === "on") el.addEventListener(k.slice(2), v);
				else if (k === "value") el.value = v;
				else if (k === "checked" || k === "disabled" || k === "selected" || k === "hidden") el[k] = !!v;
				else el.setAttribute(k, v === true ? "" : v);
			});
		}
		for (var i = 2; i < arguments.length; i++) add(el, arguments[i]);
		return el;
	}
	function add(el, c) {
		if (c === null || c === undefined || c === false) return;
		if (Array.isArray(c)) c.forEach(function (x) { add(el, x); });
		else if (c.nodeType) el.appendChild(c);
		else el.appendChild(document.createTextNode(String(c)));
	}
	function clear(el) { while (el.firstChild) el.removeChild(el.firstChild); return el; }
	var ICONS = {
		home: "M3 11l9-8 9 8M5 10v10h5v-6h4v6h5V10",
		users: "M16 20v-2a4 4 0 00-4-4H6a4 4 0 00-4 4v2M9 10a4 4 0 100-8 4 4 0 000 8M22 20v-2a4 4 0 00-3-3.9M16 2.1a4 4 0 010 7.8",
		clock: "M12 22a10 10 0 100-20 10 10 0 000 20M12 6v6l4 2",
		calendar: "M3 6a2 2 0 012-2h14a2 2 0 012 2v14a2 2 0 01-2 2H5a2 2 0 01-2-2zM16 2v4M8 2v4M3 10h18",
		wallet: "M20 7H5a2 2 0 010-4h13v4M3 5v14a2 2 0 002 2h15V7M16 14h.01",
		briefcase: "M3 7h18v13H3zM8 7V4h8v3M3 13h18",
		settings: "M12 15a3 3 0 100-6 3 3 0 000 6M19.4 15a1.7 1.7 0 00.3 1.8l.1.1a2 2 0 11-2.8 2.8l-.1-.1a1.7 1.7 0 00-1.8-.3 1.7 1.7 0 00-1 1.5V21a2 2 0 11-4 0v-.1a1.7 1.7 0 00-1.1-1.5 1.7 1.7 0 00-1.8.3l-.1.1a2 2 0 11-2.8-2.8l.1-.1a1.7 1.7 0 00.3-1.8 1.7 1.7 0 00-1.5-1H3a2 2 0 110-4h.1a1.7 1.7 0 001.5-1.1 1.7 1.7 0 00-.3-1.8l-.1-.1a2 2 0 112.8-2.8l.1.1a1.7 1.7 0 001.8.3H9a1.7 1.7 0 001-1.5V3a2 2 0 114 0v.1a1.7 1.7 0 001 1.5 1.7 1.7 0 001.8-.3l.1-.1a2 2 0 112.8 2.8l-.1.1a1.7 1.7 0 00-.3 1.8V9a1.7 1.7 0 001.5 1H21a2 2 0 110 4h-.1a1.7 1.7 0 00-1.5 1z",
		report: "M4 20V10M10 20V4M16 20v-7M22 20H2",
		menu: "M3 6h18M3 12h18M3 18h18",
		chev: "M6 9l6 6 6-6",
		plus: "M12 5v14M5 12h14",
		x: "M6 6l12 12M18 6L6 18",
	};
	function icon(name) {
		var ns = "http://www.w3.org/2000/svg";
		var svg = document.createElementNS(ns, "svg");
		svg.setAttribute("viewBox", "0 0 24 24"); svg.setAttribute("class", "ico");
		var p = document.createElementNS(ns, "path"); p.setAttribute("d", ICONS[name] || ICONS.report);
		svg.appendChild(p); return svg;
	}

	// ------------------------------------------------------------------ network
	function plain(html) { var d = document.createElement("div"); d.innerHTML = String(html || ""); return d.textContent || ""; }
	function serverMessages(res) {
		var out = [];
		try {
			if (res && res._server_messages) {
				JSON.parse(res._server_messages).forEach(function (m) {
					try { out.push(plain(JSON.parse(m).message)); } catch (e) { out.push(plain(m)); }
				});
			}
		} catch (e) { /* ignore */ }
		return out;
	}
	function api(fn, args) {
		var body = Object.assign({ lang: S.lang }, args || {});
		return fetch(API + fn, {
			method: "POST", credentials: "same-origin",
			headers: { "Content-Type": "application/json", "X-Frappe-CSRF-Token": CFG.csrf, "Accept": "application/json" },
			body: JSON.stringify(body),
		}).then(function (r) {
			return r.text().then(function (txt) {
				var j = {};
				try { j = JSON.parse(txt); } catch (e) { /* not json */ }
				if (r.status === 401 || r.status === 403 && /CSRF|Session/i.test(txt)) {
					toast(t("expired"), "err"); setTimeout(function () { location.href = "/login?redirect-to=/amy-hr"; }, 1200);
					throw new Error("auth");
				}
				if (!r.ok) {
					var msgs = serverMessages(j);
					var m = msgs.length ? msgs.join("\n") : (j.exception ? plain(String(j.exception).split(":").slice(1).join(":")) : t("error"));
					var e = new Error(m); e.handled = false; throw e;
				}
				serverMessages(j).forEach(function (m) { toast(m); });
				return j.message;
			});
		});
	}
	function toast(msg, kind) {
		var box = document.getElementById("toasts");
		if (!box) { box = h("div", { id: "toasts", class: "toasts" }); document.body.appendChild(box); }
		var el = h("div", { class: "toast" + (kind ? " " + kind : "") }, msg);
		box.appendChild(el);
		setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, kind === "err" ? 7000 : 3500);
	}
	function fail(e) { if (e && e.message !== "auth") toast(e.message || t("error"), "err"); }

	// ------------------------------------------------------------------ modals
	function modal(title, body, buttons) {
		var bg = h("div", { class: "modal-bg" });
		var close = function () { if (bg.parentNode) bg.parentNode.removeChild(bg); };
		var row = h("div", { class: "row" });
		(buttons || []).forEach(function (b) {
			row.appendChild(h("button", {
				class: "btn " + (b.cls || ""), text: b.label,
				onclick: function () { var r = b.fn ? b.fn() : true; if (r !== false) close(); },
			}));
		});
		bg.appendChild(h("div", { class: "modal", role: "dialog" }, h("h3", { text: title }), body, row));
		bg.addEventListener("mousedown", function (ev) { if (ev.target === bg) close(); });
		document.body.appendChild(bg);
		return close;
	}
	function confirmBox(msg, ok, danger) {
		modal(t("confirm"), h("div", { text: msg }), [
			{ label: t("cancel") },
			{ label: t("ok"), cls: danger ? "bad" : "pri", fn: function () { ok(); } },
		]);
	}

	// ------------------------------------------------------------------ formatting
	var TONES = {
		ok: ["Approved", "Active", "Paid", "Present", "Completed", "Enrolled", "Hired", "Accepted", "Done", "Open", "Acknowledged", "Submitted"],
		warn: ["Pending", "Draft", "Late", "Incomplete", "Interview", "Screening", "Offer", "Applied", "Slips Generated", "On Leave", "On Hold", "Repaying"],
		bad: ["Rejected", "Cancelled", "Absent", "Terminated", "Inactive", "Blocked", "Locked", "Out Of Location", "Closed", "Ended"],
	};
	function tone(v) {
		for (var k in TONES) if (TONES[k].indexOf(v) >= 0) return k;
		return "";
	}
	function num(v, p) {
		var n = Number(v);
		if (!isFinite(n)) return v === null || v === undefined ? "" : String(v);
		return n.toLocaleString("en-US", { minimumFractionDigits: p === undefined ? 0 : p, maximumFractionDigits: p === undefined ? 2 : p });
	}
	function selLabel(f, v) {
		if (!f || !f.options || !Array.isArray(f.options)) return v;
		for (var i = 0; i < f.options.length; i++) if (f.options[i].value === v) return f.options[i].label || v;
		return v;
	}
	function cell(f, v) {
		if (v === null || v === undefined || v === "") return "";
		switch (f.fieldtype) {
			case "Check": return v ? "✓" : "";
			case "Currency": return num(v, 2);
			case "Float": case "Percent": return num(v, f.precision ? Number(f.precision) : 2);
			case "Int": return num(v, 0);
			case "Select":
				return f.fieldname === "status" || tone(v) ? h("span", { class: "chip " + tone(v), text: selLabel(f, v) }) : selLabel(f, v);
			default:
				return String(v).length > 80 ? String(v).slice(0, 80) + "…" : String(v);
		}
	}
	function isNum(f) { return ["Currency", "Float", "Int", "Percent"].indexOf(f.fieldtype) >= 0; }

	// ------------------------------------------------------------------ routing
	function parseHash() {
		var raw = (location.hash || "#/dashboard").slice(1);
		var q = raw.indexOf("?"), path = q >= 0 ? raw.slice(0, q) : raw, qs = q >= 0 ? raw.slice(q + 1) : "";
		var parts = path.split("/").filter(Boolean).map(decodeURIComponent);
		var params = {};
		qs.split("&").forEach(function (kv) {
			if (!kv) return; var i = kv.indexOf("="); var k = decodeURIComponent(i < 0 ? kv : kv.slice(0, i));
			params[k] = i < 0 ? "" : decodeURIComponent(kv.slice(i + 1));
		});
		return { parts: parts, params: params };
	}
	function href(parts, params) {
		var p = "#/" + parts.map(encodeURIComponent).join("/");
		var q = Object.keys(params || {}).filter(function (k) { return params[k] !== "" && params[k] !== undefined; })
			.map(function (k) { return encodeURIComponent(k) + "=" + encodeURIComponent(params[k]); }).join("&");
		return q ? p + "?" + q : p;
	}
	function go(h2) {
		if (S.dirty) {
			confirmBox(t("unsaved"), function () { S.dirty = false; location.hash = h2; }, true);
			return;
		}
		location.hash = h2;
	}
	document.addEventListener("click", function (ev) {
		var a = ev.target.closest && ev.target.closest("a[href^='#/']");
		if (!a || !S.dirty) return;
		ev.preventDefault(); go(a.getAttribute("href"));
	});
	window.addEventListener("beforeunload", function (ev) { if (S.dirty) { ev.preventDefault(); ev.returnValue = ""; } });
	window.addEventListener("hashchange", function () { if (!S.dirty) route(); else { S.dirty = false; route(); } });

	// ------------------------------------------------------------------ shell
	function build() {
		document.documentElement.lang = S.lang;
		document.documentElement.dir = S.lang === "ar" ? "rtl" : "ltr";
		document.title = CFG.title || "Amy HR";
		var u = S.boot.user;
		var nav = h("div", { class: "nav" });
		nav.appendChild(h("a", { href: "#/dashboard", "data-r": "dashboard" }, icon("home"), t("dashboard")));
		S.boot.groups.forEach(function (g) {
			var open = S.openGroups[g.key] !== false;
			var items = h("div", { class: "grp-items" }, g.items.map(function (it) {
				var hr = it.single ? href(["single", it.doctype]) : href(["list", it.doctype]);
				return h("a", { href: hr, "data-r": it.doctype }, it.label);
			}));
			var grp = h("div", { class: "grp" + (open ? "" : " closed") },
				h("div", { class: "grp-h", onclick: function () { S.openGroups[g.key] = grp.classList.contains("closed"); grp.classList.toggle("closed"); } },
					icon(g.icon), g.label, h("span", { class: "chev" }, icon("chev"))),
				items);
			nav.appendChild(grp);
		});
		if (S.boot.reports.length) {
			nav.appendChild(h("div", { class: "grp" },
				h("div", { class: "grp-h" }, icon("report"), t("reports")),
				h("div", { class: "grp-items" }, S.boot.reports.map(function (r) {
					return h("a", { href: href(["report", r.name]), "data-r": "report:" + r.name }, r.label);
				}))));
		}
		var shell = h("div", { class: "shell", id: "shell" },
			h("aside", { class: "side" },
				h("div", { class: "brand" }, h("img", { src: (CFG.assets || "/assets/amy_time") + "/images/logo.png", alt: "" }), CFG.title || "Amy HR"),
				nav),
			h("div", { class: "main" },
				h("div", { class: "top" },
					h("button", { class: "btn ico-btn menu-btn", onclick: function () { shell.classList.toggle("open"); }, "aria-label": "menu" }, icon("menu")),
					h("div", { class: "grow" }),
					h("button", { class: "btn sm", onclick: function () { S.lang = S.lang === "ar" ? "en" : "ar"; try { localStorage.setItem("amyhr_lang", S.lang); } catch (e) { /* */ } S.metas = {}; start(); } }, t("lang")),
					h("span", { class: "crumb", text: u.full_name || u.name }),
					h("button", { class: "btn sm", onclick: signout }, t("signout"))),
				h("div", { class: "content", id: "content" })));
		shell.addEventListener("click", function (ev) { if (ev.target.closest(".nav a")) shell.classList.remove("open"); });
		clear($app).appendChild(shell);
	}
	function signout() {
		fetch("/api/method/logout", { method: "POST", credentials: "same-origin", headers: { "X-Frappe-CSRF-Token": CFG.csrf } })
			.finally(function () { location.href = "/login"; });
	}
	function setActive(key) {
		var as = document.querySelectorAll(".nav a");
		for (var i = 0; i < as.length; i++) as[i].classList.toggle("on", as[i].getAttribute("data-r") === key);
	}
	function content() { return clear(document.getElementById("content")); }
	function loading() { content().appendChild(h("div", { class: "empty" }, h("span", { class: "spin" }))); }

	function route() {
		if (!S.boot) return;
		var r = parseHash(), p = r.parts, view = p[0] || "dashboard";
		S.dirty = false;
		window.scrollTo(0, 0);
		var run;
		if (view === "dashboard") { setActive("dashboard"); run = viewDashboard(); }
		else if (view === "list" && p[1]) { setActive(p[1]); run = viewList(p[1], r.params); }
		else if (view === "form" && p[1]) { setActive(p[1]); run = viewForm(p[1], p[2], r.params); }
		else if (view === "new" && p[1]) { setActive(p[1]); run = viewForm(p[1], null, r.params); }
		else if (view === "single" && p[1]) { setActive(p[1]); run = viewForm(p[1], p[1], r.params); }
		else if (view === "report" && p[1]) { setActive("report:" + p[1]); run = viewReport(p[1]); }
		else { location.hash = "#/dashboard"; return; }
		loading();
		Promise.resolve(run).catch(function (e) { fail(e); content().appendChild(h("div", { class: "empty", text: (e && e.message) || t("error") })); });
	}
	function getMeta(dt) {
		if (S.metas[dt]) return Promise.resolve(S.metas[dt]);
		return api("meta", { doctype: dt }).then(function (m) { S.metas[dt] = m; return m; });
	}

	// ------------------------------------------------------------------ dashboard
	function viewDashboard() {
		return api("dashboard").then(function (d) {
			var c = content();
			c.appendChild(h("div", { class: "head" }, h("h1", { text: t("dashboard") }), h("div", { class: "grow" }), h("span", { class: "crumb", text: d.today })));
			var tiles = h("div", { class: "tiles" });
			d.tiles.forEach(function (x) {
				var hr = href(["list", x.doctype], { f: JSON.stringify(x.filters) });
				tiles.appendChild(h("a", { class: "tile " + (x.value ? x.tone : "zero"), href: hr },
					h("div", { class: "n", text: num(x.value, 0) }), h("div", { class: "l", text: x.label })));
			});
			c.appendChild(tiles);
			var cols = h("div", { class: "cols" });
			if (d.attendance) {
				var chips = h("div", { class: "att-row" });
				var keys = Object.keys(d.attendance);
				keys.forEach(function (k) {
					chips.appendChild(h("a", { class: "chip " + tone(k), href: href(["list", "Amy Daily Record"], { f: JSON.stringify({ date: d.today, status: k }) }), text: k + " · " + d.attendance[k] }));
				});
				cols.appendChild(h("div", { class: "card" }, h("h2", { text: t("today") }), keys.length ? chips : h("div", { class: "empty", text: t("none") })));
			}
			var pl = h("div", { class: "card" }, h("h2", { text: t("pendingLeave") }));
			if (!d.pending_leave.length) pl.appendChild(h("div", { class: "empty", text: t("none") }));
			else {
				pl.appendChild(h("div", { class: "tbl-wrap" }, h("table", null, h("tbody", null, d.pending_leave.map(function (r) {
					return h("tr", { class: "click", onclick: function () { go(href(["form", "Amy Leave Request", r.name])); } },
						h("td", { text: r.employee_name || r.employee }), h("td", { text: r.leave_type }),
						h("td", { text: r.from_date + " → " + r.to_date }), h("td", { class: "num", text: r.days }));
				})))));
			}
			cols.appendChild(pl);
			c.appendChild(cols);
		});
	}

	// ------------------------------------------------------------------ list
	function viewList(dt, params) {
		return getMeta(dt).then(function (m) {
			var filters = {};
			try { filters = params.f ? JSON.parse(params.f) : {}; } catch (e) { filters = {}; }
			var SF = m.status_field || "status";
			if (params.status) filters[SF] = params.status;
			var page = Number(params.p || 1), q = params.q || "";
			var state = { page: page, q: q, filters: filters };
			var c = content();
			var body = h("div");
			var head = h("div", { class: "head" }, h("h1", { text: m.label }), h("div", { class: "grow" }),
				m.permissions.create ? h("a", { class: "btn pri", href: href(["new", dt]) }, icon("plus"), t("newdoc")) : null);
			var search = h("input", { type: "search", class: "search", placeholder: t("search"), value: q });
			var sel = null;
			if (m.status_options.length) {
				sel = h("select", { onchange: function () { state.filters = Object.assign({}, state.filters); if (sel.value) state.filters[SF] = sel.value; else delete state.filters[SF]; state.page = 1; load(); } },
					h("option", { value: "", text: t("all") }),
					m.status_options.map(function (o) { return h("option", { value: o.value, text: o.label, selected: state.filters[SF] === o.value }); }));
			}
			var timer = null;
			search.addEventListener("input", function () { clearTimeout(timer); timer = setTimeout(function () { state.q = search.value; state.page = 1; load(); }, 300); });
			var chips = h("div", { class: "att-row" });
			c.appendChild(head);
			c.appendChild(h("div", { class: "bar" }, search, sel, chips));
			c.appendChild(body);
			function load() {
				clear(body).appendChild(h("div", { class: "empty" }, h("span", { class: "spin" })));
				var fl = state.filters;
				clear(chips);
				Object.keys(fl).forEach(function (k) {
					if (k === SF && sel) return;
					var fd = m.fields.filter(function (f) { return f.fieldname === k; })[0];
					var v = fl[k]; var txt = Array.isArray(v) ? v[0] + " " + JSON.stringify(v[1]) : v;
					chips.appendChild(h("span", { class: "chip info" }, (fd ? fd.label : k) + ": " + txt + " ",
						h("a", { href: "javascript:void(0)", onclick: function () { delete state.filters[k]; load(); }, text: "×" })));
				});
				api("list_docs", { doctype: dt, filters: JSON.stringify(fl), search: state.q, page: state.page, page_size: 25 }).then(function (res) {
					renderTable(res);
				}).catch(function (e) { fail(e); clear(body).appendChild(h("div", { class: "empty", text: e.message })); });
			}
			function renderTable(res) {
				var fmap = {}; m.fields.forEach(function (f) { fmap[f.fieldname] = f; });
				var cols = res.columns.map(function (k) { return fmap[k] || { fieldname: k, label: k, fieldtype: "Data" }; });
				clear(body);
				if (!res.rows.length) { body.appendChild(h("div", { class: "empty", text: t("none") })); return; }
				var thead = h("thead", null, h("tr", null, h("th", { text: "#" }), cols.map(function (f) { return h("th", { class: isNum(f) ? "num" : "", text: f.label }); })));
				var tbody = h("tbody", null, res.rows.map(function (r) {
					return h("tr", { class: "click", onclick: function () { go(href(["form", dt, r.name])); } },
						h("td", { class: "crumb", text: r.name }),
						cols.map(function (f) { return h("td", { class: isNum(f) ? "num" : "" }, cell(f, r[f.fieldname])); }));
				}));
				body.appendChild(h("div", { class: "tbl-wrap" }, h("table", null, thead, tbody)));
				var pages = Math.max(Math.ceil(res.total / res.page_size), 1);
				body.appendChild(h("div", { class: "pager" },
					h("button", { class: "btn sm", disabled: res.page <= 1, onclick: function () { state.page = res.page - 1; load(); } }, t("prev")),
					h("span", { text: t("page") + " " + res.page + " " + t("of") + " " + pages + " · " + num(res.total, 0) + " " + t("records") }),
					h("button", { class: "btn sm", disabled: res.page >= pages, onclick: function () { state.page = res.page + 1; load(); } }, t("next"))));
			}
			load();
		});
	}

	// ------------------------------------------------------------------ form helpers
	function dep(doc, expr) {
		if (!expr) return true;
		try {
			if (expr.indexOf("eval:") === 0) return !!(new Function("doc", "return (" + expr.slice(5) + ");")(doc));
			return !!doc[expr];
		} catch (e) { return true; }
	}
	function toInputDT(v) { return v ? String(v).replace(" ", "T").slice(0, 16) : ""; }
	function fromInputDT(v) { return v ? v.replace("T", " ") + ":00" : null; }
	function defaultValue(f, today) {
		var d = f.default;
		if (d === null || d === undefined || d === "") return f.fieldtype === "Check" ? 0 : null;
		if (d === "Today" || d === "today") return today;
		if (f.fieldtype === "Check" || f.fieldtype === "Int" || f.fieldtype === "Float" || f.fieldtype === "Currency" || f.fieldtype === "Percent") return Number(d) || 0;
		if (String(d).indexOf(":") === 0 || String(d).indexOf("__") === 0) return null;
		return d;
	}

	function linkInput(f, doc, onChange, disabled, filtersFn) {
		var wrap = h("div", { class: "ac" });
		var input = h("input", { type: "text", value: doc[f.fieldname] || "", disabled: disabled, autocomplete: "off", placeholder: t("select") });
		var menu = h("div", { class: "menu", hidden: true });
		var timer = null, items = [], hi = -1;
		function show(rows) {
			items = rows; clear(menu); hi = -1;
			if (!rows.length) { menu.hidden = true; return; }
			rows.forEach(function (r) {
				menu.appendChild(h("div", { onmousedown: function (ev) { ev.preventDefault(); pick(r.value); } }, r.value, r.description ? h("small", { text: r.description }) : null));
			});
			menu.hidden = false;
		}
		function pick(v) { input.value = v; menu.hidden = true; doc[f.fieldname] = v; onChange(v); }
		input.addEventListener("input", function () {
			doc[f.fieldname] = input.value || null; onChange(null, true);
			clearTimeout(timer);
			timer = setTimeout(function () {
				api("search_link", { doctype: f.options, txt: input.value, filters: JSON.stringify(filtersFn ? filtersFn() : {}) }).then(show).catch(function () { menu.hidden = true; });
			}, 220);
		});
		input.addEventListener("focus", function () {
			if (disabled) return;
			api("search_link", { doctype: f.options, txt: input.value, filters: JSON.stringify(filtersFn ? filtersFn() : {}) }).then(show).catch(function () { /* */ });
		});
		input.addEventListener("blur", function () { setTimeout(function () { menu.hidden = true; }, 120); });
		input.addEventListener("keydown", function (ev) {
			if (menu.hidden || !items.length) return;
			if (ev.key === "ArrowDown" || ev.key === "ArrowUp") {
				ev.preventDefault(); hi = (hi + (ev.key === "ArrowDown" ? 1 : -1) + items.length) % items.length;
				Array.prototype.forEach.call(menu.children, function (c, i) { c.classList.toggle("hi", i === hi); });
			} else if (ev.key === "Enter" && hi >= 0) { ev.preventDefault(); pick(items[hi].value); }
			else if (ev.key === "Escape") menu.hidden = true;
		});
		wrap.appendChild(input); wrap.appendChild(menu);
		wrap.setValue = function (v) { input.value = v || ""; };
		return wrap;
	}

	function fileInput(f, doc, onChange, disabled, docname, dt) {
		var link = h("a", { target: "_blank", rel: "noopener" });
		function paint() { link.textContent = doc[f.fieldname] ? String(doc[f.fieldname]).split("/").pop() : ""; link.setAttribute("href", doc[f.fieldname] || "#"); link.hidden = !doc[f.fieldname]; }
		paint();
		var file = h("input", { type: "file", hidden: true, accept: f.fieldtype === "Attach Image" ? "image/*" : null });
		file.addEventListener("change", function () {
			if (!file.files[0]) return;
			var fd = new FormData(); fd.append("file", file.files[0]); fd.append("is_private", "1");
			if (docname && dt) { fd.append("doctype", dt); fd.append("docname", docname); fd.append("fieldname", f.fieldname); }
			fetch("/api/method/upload_file", { method: "POST", body: fd, credentials: "same-origin", headers: { "X-Frappe-CSRF-Token": CFG.csrf } })
				.then(function (r) { return r.json(); }).then(function (j) {
					if (!j.message) throw new Error(t("error"));
					doc[f.fieldname] = j.message.file_url; paint(); onChange();
				}).catch(fail);
		});
		return h("div", { class: "filebox" }, link, disabled ? null : h("button", { class: "btn sm", type: "button", onclick: function () { file.click(); } }, t("upload")), file);
	}

	// one input for any field type; `ctx` carries the row/doc and a change callback
	function inputFor(f, doc, onChange, opts) {
		opts = opts || {};
		var ro = !!(f.read_only || opts.readonly || (f.set_only_once && doc.name && !doc.__islocal));
		var ft = f.fieldtype, v = doc[f.fieldname];
		var el;
		function set(val) { doc[f.fieldname] = val; onChange(); }
		if (ft === "Check") {
			el = h("input", { type: "checkbox", checked: !!v, disabled: ro, onchange: function (ev) { set(ev.target.checked ? 1 : 0); } });
		} else if (ft === "Select") {
			el = h("select", { disabled: ro, onchange: function (ev) { set(ev.target.value); } },
				(f.options || []).map(function (o) { return h("option", { value: o.value, text: o.label, selected: (v || "") === o.value }); }));
			if (v && !(f.options || []).some(function (o) { return o.value === v; })) el.insertBefore(h("option", { value: v, text: v, selected: true }), el.firstChild);
		} else if (ft === "Link") {
			el = linkInput(f, doc, function (val, typing) { onChange(val, typing); }, ro, opts.linkFilters ? function () { return opts.linkFilters(f); } : null);
		} else if (ft === "Date") {
			el = h("input", { type: "date", value: v || "", disabled: ro, onchange: function (ev) { set(ev.target.value || null); } });
		} else if (ft === "Datetime") {
			el = h("input", { type: "datetime-local", value: toInputDT(v), disabled: ro, onchange: function (ev) { set(fromInputDT(ev.target.value)); } });
		} else if (ft === "Time") {
			el = h("input", { type: "time", step: "1", value: v || "", disabled: ro, onchange: function (ev) { set(ev.target.value ? (ev.target.value.length === 5 ? ev.target.value + ":00" : ev.target.value) : null); } });
		} else if (ft === "Int" || ft === "Float" || ft === "Currency" || ft === "Percent") {
			el = h("input", { type: "number", step: ft === "Int" ? "1" : "any", value: v === null || v === undefined ? "" : v, disabled: ro,
				oninput: function (ev) { var x = ev.target.value; doc[f.fieldname] = x === "" ? null : Number(x); onChange(null, true); } });
		} else if (ft === "Text" || ft === "Small Text" || ft === "Long Text" || ft === "Text Editor" || ft === "Code" || ft === "JSON") {
			el = h("textarea", { disabled: ro, oninput: function (ev) { doc[f.fieldname] = ev.target.value; onChange(null, true); } }); el.value = v || "";
		} else if (ft === "Attach" || ft === "Attach Image") {
			el = fileInput(f, doc, onChange, ro, doc.name, opts.doctype);
		} else if (ft === "Password") {
			el = h("input", { type: "password", disabled: ro, autocomplete: "new-password", oninput: function (ev) { doc[f.fieldname] = ev.target.value; onChange(null, true); } });
		} else {
			el = h("input", { type: "text", value: v === null || v === undefined ? "" : v, disabled: ro, oninput: function (ev) { doc[f.fieldname] = ev.target.value; onChange(null, true); } });
		}
		return el;
	}
	var WIDE = { "Text": 1, "Small Text": 1, "Long Text": 1, "Text Editor": 1, "Code": 1, "JSON": 1, "Table": 1 };

	// ------------------------------------------------------------------ form view
	var RELATED = {
		"Amy Employee": [["Amy Leave Request", "employee"], ["Amy Employment Contract", "employee"], ["Amy Salary Slip", "employee"],
			["Amy Daily Record", "employee"], ["Amy Employee Advance", "employee"], ["Amy Penalty", "employee"], ["Amy Punch", "employee"], ["Amy Device", "employee"]],
		"Amy Payroll Run": [["Amy Salary Slip", "payroll_run"]],
		"Amy Job Opening": [["Amy Job Applicant", "job_opening"]],
		"Amy Leave Type": [["Amy Leave Ledger Entry", "leave_type"]],
		"Amy Department": [["Amy Employee", "department"]],
		"Amy Daily Record": [["Amy Punch", "employee"]],
	};
	var NEW_FROM = {
		"Amy Employee": [["Amy Employment Contract", "employee"], ["Amy End of Service", "employee"], ["Amy Leave Request", "employee"],
			["Amy Employee Advance", "employee"], ["Amy Penalty", "employee"], ["Amy Additional Salary", "employee"]],
	};

	function viewForm(dt, name, params) {
		return getMeta(dt).then(function (m) {
			var isNew = !name;
			var loadDoc = isNew ? api("new_doc", { doctype: dt, defaults: JSON.stringify(params || {}) }) : api("get_doc", { doctype: dt, name: name });
			return loadDoc.then(function (res) {
				var doc = res.doc, perms = res.permissions || m.permissions;
				if (isNew) {
					doc.__islocal = 1;
					m.fields.forEach(function (f) { if (f.fieldtype !== "Section Break" && f.fieldtype !== "Column Break" && f.fieldtype !== "Tab Break" && (doc[f.fieldname] === undefined || doc[f.fieldname] === null)) { var d = defaultValue(f, S.boot.today); if (d !== null) doc[f.fieldname] = d; } });
				}
				S.doc = doc; S.meta = m;
				renderForm(m, doc, perms, isNew);
			});
		});
	}

	function renderForm(m, doc, perms, isNew) {
		var c = content();
		var canWrite = isNew ? !!perms.create : !!perms.write;
		var fieldEls = {}, secEls = [], links = {};
		var title = isNew ? t("newRec") : (doc[m.title_field] || doc.name);
		var SFN = m.status_field || "status";
		var statusChip = h("span", { class: "chip " + tone(doc[SFN]), text: doc[SFN] ? selLabel(m.fields.filter(function (f) { return f.fieldname === (m.status_field || "status"); })[0], doc[m.status_field || "status"]) : "" });
		var saveBtn = h("button", { class: "btn pri", disabled: !canWrite, onclick: save }, t("save"));
		var dirtyMark = h("span", { class: "chip warn", hidden: true, text: t("notSaved") });
		var actions = h("div", { class: "att-row" });
		var back = m.single ? null : h("a", { class: "btn", href: href(["list", m.doctype]) }, t("back"));
		c.appendChild(h("div", { class: "head" }, back, h("h1", { text: m.label + (isNew || m.single ? "" : " · " + title) }), statusChip, dirtyMark,
			h("div", { class: "grow" }), actions, saveBtn,
			!isNew && !m.single && perms["delete"] ? h("button", { class: "btn bad", onclick: del }, t("del")) : null));
		if (!isNew && !m.single && doc[m.title_field] && doc[m.title_field] !== doc.name) c.appendChild(h("div", { class: "crumb", style: "margin:-8px 0 12px", text: doc.name }));
		if (!canWrite) c.appendChild(h("div", { class: "chip info", style: "margin-bottom:12px", text: t("noperm") }));

		function markDirty(typing) { if (!S.dirty) { S.dirty = true; dirtyMark.hidden = false; } refresh(); }
		function refresh() {
			secEls.forEach(function (s) { s.el.hidden = !dep(doc, s.dep); });
			Object.keys(fieldEls).forEach(function (k) { var e = fieldEls[k]; e.wrap.hidden = !dep(doc, e.f.depends_on); });
		}
		function applyFetch(linkField, value) {
			var targets = m.fields.filter(function (f) { return f.fetch_from && f.fetch_from.split(".")[0] === linkField; });
			if (!targets.length || !value) return;
			var lf = m.fields.filter(function (f) { return f.fieldname === linkField; })[0];
			api("fetch_fields", { doctype: lf.options, name: value, fields: JSON.stringify(targets.map(function (f) { return f.fetch_from.split(".")[1]; })) }).then(function (vals) {
				targets.forEach(function (f) {
					var key = f.fetch_from.split(".")[1];
					if (vals[key] !== undefined) { doc[f.fieldname] = vals[key]; var e = fieldEls[f.fieldname]; if (e && e.input && e.input.tagName === "INPUT") e.input.value = vals[key] === null ? "" : vals[key]; }
				});
			}).catch(function () { /* optional convenience */ });
		}
		function caption(f, wrap) {
			var cap = wrap.querySelector(".cap");
			if (!cap || !doc[f.fieldname] || f.options === "User" || f.options === "Company") return;
			api("link_titles", { pairs: JSON.stringify([[f.options, doc[f.fieldname]]]) }).then(function (r) {
				var v = r[f.options + "::" + doc[f.fieldname]]; cap.textContent = v && v !== doc[f.fieldname] ? v : "";
			}).catch(function () { /* */ });
		}

		// sections
		var cur = null, grid = null;
		function startSection(label, depends, collapsible) {
			var card = h("div", { class: "card" });
			if (label) card.appendChild(h("div", { class: "sec-title", text: label }));
			grid = h("div", { class: "grid" });
			card.appendChild(grid);
			secEls.push({ el: card, dep: depends });
			c.appendChild(card); cur = card;
		}
		startSection("", "");
		m.fields.forEach(function (f) {
			if (f.fieldtype === "Section Break" || f.fieldtype === "Tab Break") { startSection(f.label, f.depends_on); return; }
			if (f.fieldtype === "Column Break") return;
			var wrap = h("div", { class: "fld" + (WIDE[f.fieldtype] ? " wide" : "") + (f.fieldtype === "Check" ? " chk" : "") });
			var el;
			if (f.fieldtype === "Table") {
				el = gridTable(f, m.children[f.fieldname], doc, canWrite, markDirty);
				wrap.appendChild(h("label", { text: f.label })); wrap.appendChild(el);
			} else {
				el = inputFor(f, doc, function (val, typing) {
					if (f.fieldtype === "Link" && val) { applyFetch(f.fieldname, val); caption(f, wrap); }
					markDirty(typing);
				}, { readonly: !canWrite, doctype: m.doctype });
				var lab = h("label", null, f.label, f.reqd ? h("span", { class: "req", text: " *" }) : null);
				if (f.fieldtype === "Check") { wrap.appendChild(el); wrap.appendChild(lab); } else { wrap.appendChild(lab); wrap.appendChild(el); }
				if (f.description) wrap.appendChild(h("div", { class: "desc", text: f.description }));
				if (f.fieldtype === "Link") { wrap.appendChild(h("div", { class: "cap" })); links[f.fieldname] = wrap; }
			}
			grid.appendChild(wrap);
			fieldEls[f.fieldname] = { wrap: wrap, f: f, input: el.tagName ? (el.querySelector ? (el.querySelector("input") || el) : el) : el };
		});
		// drop empty sections (layout breaks with nothing visible)
		secEls.forEach(function (s) { if (!s.el.querySelector(".fld")) s.el.parentNode && s.el.parentNode.removeChild(s.el); });
		refresh();
		Object.keys(links).forEach(function (k) { caption(fieldEls[k].f, links[k]); });

		// extras: employee overview + related lists
		var extra = h("div");
		c.appendChild(extra);
		if (!isNew && m.doctype === "Amy Employee") {
			api("employee_overview", { employee: doc.name }).then(function (o) {
				var cols = h("div", { class: "cols" });
				cols.appendChild(h("div", { class: "card" }, h("h2", { text: t("leaveBal") }),
					o.leave.length ? h("div", { class: "tbl-wrap" }, h("table", null, h("tbody", null, o.leave.map(function (r) { return h("tr", null, h("td", { text: r.leave_type }), h("td", { class: "num", text: num(r.balance, 2) })); })))) : h("div", { class: "empty", text: t("none") })));
				cols.appendChild(h("div", { class: "card" }, h("h2", { text: t("slips") }),
					o.slips.length ? h("div", { class: "tbl-wrap" }, h("table", null, h("tbody", null, o.slips.map(function (r) {
						return h("tr", { class: "click", onclick: function () { go(href(["form", "Amy Salary Slip", r.name])); } },
							h("td", { text: r.start_date + " → " + r.end_date }), h("td", { class: "num", text: num(r.net_pay, 2) }), h("td", null, h("span", { class: "chip " + tone(r.status), text: r.status_label || r.status })));
					})))) : h("div", { class: "empty", text: t("none") })));
				extra.appendChild(cols);
			}).catch(function () { /* optional panel */ });
		}
		var rel = RELATED[m.doctype];
		if (!isNew && rel) {
			var rb = h("div", { class: "card" }, h("h2", { text: t("related") }));
			var row = h("div", { class: "att-row" });
			rel.forEach(function (r) {
				var allowed = S.boot.groups.some(function (g) { return g.items.some(function (i) { return i.doctype === r[0]; }); });
				if (!allowed) return;
				var f = {}; f[r[1]] = doc.name;
				row.appendChild(h("a", { class: "btn sm", href: href(["list", r[0]], { f: JSON.stringify(f) }), text: (S.boot.groups.reduce(function (acc, g) { return acc || (g.items.filter(function (i) { return i.doctype === r[0]; })[0] || {}).label; }, null)) || r[0] }));
			});
			(NEW_FROM[m.doctype] || []).forEach(function (r) {
				var meta2 = null; S.boot.groups.forEach(function (g) { g.items.forEach(function (i) { if (i.doctype === r[0]) meta2 = i; }); });
				if (!meta2) return;
				var d = {}; d[r[1]] = doc.name;
				row.appendChild(h("a", { class: "btn sm pri", href: href(["new", r[0]], d) }, icon("plus"), meta2.label));
			});
			rb.appendChild(row); extra.appendChild(rb);
		}

		// action buttons (registered controller methods + status changes)
		if (m.doctype === "Amy Location" && canWrite && navigator.geolocation) {
			actions.appendChild(h("button", { class: "btn", onclick: function () {
				navigator.geolocation.getCurrentPosition(function (pos) {
					doc.latitude = pos.coords.latitude; doc.longitude = pos.coords.longitude; markDirty();
					["latitude", "longitude"].forEach(function (k) { var e = fieldEls[k]; if (e && e.input) e.input.value = doc[k]; });
				}, function (err) { toast(err.message, "err"); });
			} }, "📍 " + (S.lang === "ar" ? "موقعي الحالي" : "Use my current position")));
		}
		if (!isNew) actions.appendChild(h("button", { class: "btn", onclick: function () { window.print(); } }, t("print")));
		if (canWrite) {
			(m.actions || []).forEach(function (a) {
				if (a.draft) {
					if (a.when && !isNew && a.when.indexOf(doc.status) < 0) return;
					actions.appendChild(h("button", { class: "btn", onclick: function () { runDraft(a); } }, a.label));
					return;
				}
				if (isNew) return;
				if (a.when && a.when.indexOf(doc[a.field || "status"]) < 0) return;
				if (a.status && doc.status === a.status) return;
				actions.appendChild(h("button", { class: "btn" + (a.status === "Rejected" || a.status === "Cancelled" ? " bad" : ""), onclick: function () { runAction(a); } }, a.label));
			});
		}
		function runDraft(a) {
			var vals = {}, body = h("div");
			(a.prompt || []).forEach(function (p) {
				var el = inputFor(Object.assign({}, p), vals, function () { }, {});
				body.appendChild(h("div", { class: "fld", style: "margin-bottom:10px" }, h("label", { text: p.label }), el));
			});
			modal(a.label, body, [{ label: t("cancel") }, { label: t("ok"), cls: "pri", fn: function () {
				api("call_draft", { doctype: m.doctype, doc: JSON.stringify(doc), method: a.method, args: JSON.stringify(vals) }).then(function (res) {
					renderForm(m, Object.assign(res.doc, isNew ? { __islocal: 1 } : {}), perms, isNew);
					S.dirty = true; var dm = document.querySelector(".chip.warn[hidden]"); if (dm) dm.hidden = false;
				}).catch(fail);
			} }]);
		}
		function runAction(a) {
			if (S.dirty) { toast(t("saveFirst"), "err"); return; }
			var exec = function (args) {
				api("run_action", { doctype: m.doctype, name: doc.name, method: a.method || null, status: a.status || null, args: JSON.stringify(args || {}) }).then(function (res) {
					S.dirty = false;
					if (res.result && typeof res.result === "object") showResult(a.label, res.result);
					else if (typeof res.result === "string" && res.result) toast(res.result, "ok");
					else toast(t("saved"), "ok");
					renderAgain(res.doc);
				}).catch(fail);
			};
			var go2 = function () {
				if (a.prompt && a.prompt.length) {
					var vals = {}, body = h("div");
					a.prompt.forEach(function (p) {
						var fld = Object.assign({}, p); var el = inputFor(fld, vals, function () { }, {});
						body.appendChild(h("div", { class: "fld", style: "margin-bottom:10px" }, h("label", { text: p.label }), el));
					});
					modal(a.label, body, [{ label: t("cancel") }, { label: t("ok"), cls: "pri", fn: function () { exec(vals); } }]);
				} else exec({});
			};
			if (a.confirm) confirmBox(a.label + " — " + t("sure"), go2, a.status === "Rejected" || a.status === "Cancelled"); else go2();
		}
		function renderAgain(newDoc) {
			S.dirty = false;
			content();
			renderForm(m, newDoc, perms, false);
		}
		function showResult(title2, r) {
			var body = h("div");
			if (Array.isArray(r)) r = { items: r };
			Object.keys(r).forEach(function (k) {
				var v = r[k];
				body.appendChild(h("div", { style: "margin-bottom:6px" }, h("b", { text: k + ": " }), Array.isArray(v) ? (v.length ? v.join(" | ") : "—") : String(v)));
			});
			modal(title2 + " · " + t("result"), body, [{ label: t("close"), cls: "pri" }]);
		}
		function save() {
			saveBtn.disabled = true;
			var payload = JSON.parse(JSON.stringify(doc));
			api("save_doc", { doctype: m.doctype, doc: JSON.stringify(payload) }).then(function (res) {
				S.dirty = false; toast(t("saved"), "ok");
				if (isNew && !m.single) { location.hash = href(["form", m.doctype, res.doc.name]); }
				else renderAgain(res.doc);
			}).catch(function (e) { fail(e); saveBtn.disabled = false; });
		}
		function del() {
			confirmBox(t("delq"), function () {
				api("delete_doc", { doctype: m.doctype, name: doc.name }).then(function () { S.dirty = false; toast(t("deleted"), "ok"); location.hash = href(["list", m.doctype]); }).catch(fail);
			}, true);
		}
	}

	function gridTable(f, cm, doc, canWrite, markDirty) {
		if (!cm) return h("div", { class: "desc", text: f.options });
		var rows = doc[f.fieldname] = doc[f.fieldname] || [];
		var cols = cm.fields.filter(function (c) { return !c.hidden && ["Section Break", "Column Break", "Tab Break", "Table"].indexOf(c.fieldtype) < 0; });
		var inList = cols.filter(function (c) { return c.in_list_view; });
		if (inList.length) cols = inList;
		var box = h("div");
		function paint() {
			clear(box);
			var head = h("tr", null, cols.map(function (c) { return h("th", { text: c.label }); }), canWrite ? h("th") : null);
			var body = h("tbody");
			rows.forEach(function (row, i) {
				body.appendChild(h("tr", null, cols.map(function (c) {
					return h("td", null, inputFor(c, row, function () { markDirty(); }, { readonly: !canWrite, doctype: cm.doctype }));
				}), canWrite ? h("td", null, h("button", { class: "btn sm bad", type: "button", title: t("remove"), onclick: function () { rows.splice(i, 1); markDirty(); paint(); } }, "×")) : null));
			});
			if (!rows.length) body.appendChild(h("tr", null, h("td", { colspan: cols.length + 1, class: "empty", text: t("none") })));
			box.appendChild(h("div", { class: "tbl-wrap sub-grid" }, h("table", null, h("thead", null, head), body)));
			if (canWrite) box.appendChild(h("div", { style: "margin-top:8px" }, h("button", { class: "btn sm", type: "button", onclick: function () {
				var row = { doctype: cm.doctype };
				cm.fields.forEach(function (c) { var d = defaultValue(c, S.boot.today); if (d !== null) row[c.fieldname] = d; });
				rows.push(row); markDirty(); paint();
			} }, icon("plus"), t("addrow"))));
		}
		paint();
		return box;
	}

	// ------------------------------------------------------------------ reports
	function viewReport(name) {
		return api("report_meta", { name: name }).then(function (rm) {
			var c = content();
			var vals = {};
			rm.filters.forEach(function (f) { if (f.default !== undefined && f.default !== null) vals[f.fieldname] = f.default; });
			var out = h("div");
			var btn = h("button", { class: "btn pri", onclick: runIt }, t("run"));
			var csvBtn = h("button", { class: "btn", disabled: true, onclick: exportCsv }, t("csv"));
			var printBtn = h("button", { class: "btn", onclick: function () { window.print(); } }, t("print"));
			var fbox = h("div", { class: "grid" }, rm.filters.map(function (f) {
				var el = inputFor(f, vals, function () { }, {});
				return h("div", { class: "fld" }, h("label", null, f.label, f.reqd ? h("span", { class: "req", text: " *" }) : null), el);
			}));
			c.appendChild(h("div", { class: "head" }, h("h1", { text: rm.label }), h("div", { class: "grow" }), btn, csvBtn, printBtn));
			c.appendChild(h("div", { class: "card" }, fbox));
			c.appendChild(out);
			var last = null;
			function runIt() {
				btn.disabled = true; clear(out).appendChild(h("div", { class: "empty" }, h("span", { class: "spin" })));
				api("run_report", { name: name, filters: JSON.stringify(vals) }).then(function (res) {
					last = res; csvBtn.disabled = !res.rows.length; clear(out);
					if (!res.rows.length) { out.appendChild(h("div", { class: "empty", text: t("none") })); return; }
					var cols = res.columns;
					var thead = h("thead", null, h("tr", null, cols.map(function (cl) { return h("th", { class: isNum(cl) ? "num" : "", text: cl.label }); })));
					var tbody = h("tbody", null, res.rows.map(function (r) {
						return h("tr", null, cols.map(function (cl, i) {
							var v = Array.isArray(r) ? r[i] : r[cl.fieldname];
							return h("td", { class: isNum(cl) ? "num" : "" }, cell(cl, v));
						}));
					}));
					out.appendChild(h("div", { class: "tbl-wrap" }, h("table", null, thead, tbody)));
					out.appendChild(h("div", { class: "pager", text: num(res.rows.length, 0) + " " + t("rows") }));
				}).catch(function (e) { fail(e); clear(out); }).finally(function () { btn.disabled = false; });
			}
			function exportCsv() {
				if (!last) return;
				var q = function (v) { v = v === null || v === undefined ? "" : String(v); return '"' + v.replace(/"/g, '""') + '"'; };
				var lines = [last.columns.map(function (cl) { return q(cl.label); }).join(",")];
				last.rows.forEach(function (r) { lines.push(last.columns.map(function (cl, i) { return q(Array.isArray(r) ? r[i] : r[cl.fieldname]); }).join(",")); });
				var blob = new Blob(["﻿" + lines.join("\r\n")], { type: "text/csv;charset=utf-8" });
				var a = h("a", { href: URL.createObjectURL(blob), download: name + ".csv" });
				document.body.appendChild(a); a.click(); document.body.removeChild(a);
			}
			if (!rm.filters.some(function (f) { return f.reqd && !vals[f.fieldname]; })) runIt(); else clear(out);
		});
	}

	// ------------------------------------------------------------------ start
	function start() {
		api("bootstrap").then(function (b) {
			S.boot = b; build(); route();
		}).catch(function (e) {
			clear($app).appendChild(h("div", { class: "login-note" }, h("h1", { text: CFG.title || "Amy HR" }), h("p", { text: e.message === "auth" ? t("expired") : (e.message || t("error")) }),
				h("a", { class: "btn pri", href: "/login?redirect-to=/amy-hr", text: t("signout") })));
		});
	}
	start();
})();
