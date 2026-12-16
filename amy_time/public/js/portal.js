/* Amy Time employee portal. Vanilla JS, no build step. */
(() => {
	"use strict";

	const A = window.AMY || {};
	const ASSETS = A.assets || "/assets/amy_time";
	const LS = (() => {
		try { localStorage.setItem("_t", "1"); localStorage.removeItem("_t"); return localStorage; }
		catch (e) { const m = {}; return { getItem: (k) => m[k] ?? null, setItem: (k, v) => { m[k] = String(v); }, removeItem: (k) => { delete m[k]; } }; }
	})();

	/* ------------------------------------------------------------------ i18n */
	const T = {
		ar: {
			app: "عمي تايم", login: "تسجيل الدخول", username: "اسم المستخدم", password: "كلمة المرور",
			activate: "تفعيل حسابي", haveCode: "عندي كود تفعيل", back: "رجوع", code: "كود التفعيل",
			newPassword: "كلمة مرور جديدة", confirmPassword: "تأكيد كلمة المرور", next: "التالي", submit: "إرسال",
			captureFace: "التقاط صورة الوجه", faceHint: "ضع وجهك داخل الدائرة وثبّت الجهاز",
			noFace: "لا يوجد وجه واضح", moveCloser: "قرّب وجهك قليلاً", holdStill: "ثبّت... جاري الالتقاط",
			loadingFace: "جاري تجهيز بصمة الوجه...", cameraError: "تعذّر تشغيل الكاميرا. اسمح بالوصول للكاميرا ثم أعد المحاولة.",
			cancel: "إلغاء", home: "الرئيسية", records: "سجلي", requests: "الطلبات", alerts: "الإشعارات", profile: "حسابي",
			checkIn: "تسجيل حضور", checkOut: "تسجيل انصراف", tapToPunch: "اضغط للتسجيل", wait: "لحظة...",
			shift: "الدوام", dayOff: "يوم راحة", noShift: "بدون دوام محدد", todayPunches: "حركات اليوم", none: "لا يوجد",
			status: "الحالة", worked: "ساعات العمل", late: "تأخير", early: "انصراف مبكر", minutes: "د",
			getLocation: "جاري تحديد موقعك...", locDenied: "لم يتم السماح بالوصول للموقع. فعّل الموقع من إعدادات المتصفح.",
			locFail: "تعذّر تحديد الموقع. تأكد من تشغيل GPS وحاول مجدداً.", needHttps: "التسجيل يحتاج اتصالاً آمناً (HTTPS).",
			punchOk: "تم تسجيل {t} الساعة {time}", punchPending: "تم الإرسال للاعتماد (خارج الموقع)",
			IN: "الحضور", OUT: "الانصراف", reasonTitle: "أنت خارج موقع العمل", reasonBody: "المسافة {d} م. اكتب سبب التسجيل من هذا المكان وسيصل للاعتماد.",
			reason: "السبب", sendForApproval: "إرسال للاعتماد", month: "الشهر", presentDays: "حضور", absentDays: "غياب", lateDays: "تأخير",
			overtime: "إضافي", noRecords: "لا توجد سجلات في هذه الفترة", newRequest: "طلب جديد", myRequests: "طلباتي",
			type: "نوع الطلب", leave: "إجازة", permission: "استئذان", overtimeReq: "عمل إضافي", checkout: "نسيان انصراف", attendance: "نسيان حضور",
			justification: "تبرير", leaveType: "نوع الإجازة", permType: "نوع المغادرة", justType: "نوع المبرر", date: "التاريخ", fromDate: "من تاريخ",
			toDate: "إلى تاريخ", fromTime: "من الساعة", toTime: "إلى الساعة", time: "الوقت", durationMin: "المدة (دقيقة)", notes: "ملاحظات",
			requestSent: "تم إرسال الطلب", cancelReq: "إلغاء الطلب", noRequests: "لا توجد طلبات", noAlerts: "لا توجد إشعارات",
			updateFace: "تحديث بصمة الوجه", faceEnrolled: "بصمة الوجه مسجلة", faceNotEnrolled: "بصمة الوجه غير مسجلة",
			faceSent: "تم إرسال طلب تحديث الوجه", faceSentApproved: "تم تحديث الوجه", faceDup: "تنبيه: الوجه مطابق لموظف آخر وسيراجعه المسؤول",
			logout: "تسجيل الخروج", language: "English", activated: "تم إرسال طلب التفعيل. سيصلك الاعتماد من الموارد البشرية ثم يمكنك الدخول.",
			activatedAuto: "تم تفعيل حسابك. يمكنك الدخول الآن.", employeeNo: "الرقم الوظيفي", department: "الإدارة", retry: "إعادة المحاولة",
			Pending: "قيد الانتظار", Approved: "معتمد", Rejected: "مرفوض", Cancelled: "ملغي",
			Present: "حاضر", Late: "متأخر", Incomplete: "غير مكتمل", Absent: "غائب", "Off Day": "يوم راحة", "On Leave": "في إجازة",
			Personal: "شخصية", Work: "عمل", Medical: "طبية", Assignment: "تكليف", "Work Mission": "مهمة عمل", Training: "تدريب", Conference: "مؤتمر",
			Annual: "سنوية", Sick: "مرضية", Marriage: "زواج", Bereavement: "وفاة", Maternity: "وضع", Hajj: "حج", Unpaid: "بدون راتب", Other: "أخرى",
			Absence: "غياب", "Early Leave": "انصراف مبكر", "Missing Punch": "نسيان بصمة",
			Monday: "الاثنين", Tuesday: "الثلاثاء", Wednesday: "الأربعاء", Thursday: "الخميس", Friday: "الجمعة", Saturday: "السبت", Sunday: "الأحد",
			offline: "لا يوجد اتصال بالخادم. حاول مرة أخرى.", genericError: "حدث خطأ غير متوقع", pay: "راتبي", leaveBalance: "أرصدة الإجازات", payslips: "قسائم الراتب", noPayslips: "لا توجد قسائم راتب بعد",
			netPay: "الصافي", grossPay: "الإجمالي", earnings: "الاستحقاقات", deductions: "الاستقطاعات", period: "الفترة", dayUnit: "يوم",
			attachCert: "صورة المستند الداعم (JPG أو PNG)", certNeeded: "هذه الإجازة تحتاج مستنداً داعماً", noBalanceTypes: "لا توجد أرصدة",
			close: "إغلاق", Paid: "مدفوع", Draft: "مسودة", "e.not_found": "غير موجود", daysCharged: "{n} يوم",
			"Annual Leave": "الإجازة السنوية", "Sick Leave": "الإجازة المرضية", "Marriage Leave": "إجازة زواج", "Hajj Leave": "إجازة حج",
			"Bereavement Leave - 1st Degree Relative": "إجازة وفاة (قريب درجة أولى)", "Bereavement Leave - 2nd Degree Relative": "إجازة وفاة (قريب درجة ثانية)",
			"Maternity Leave": "إجازة وضع", "Leave Without Pay": "إجازة بدون راتب",
			"Basic Salary": "الراتب الأساسي", "Housing Allowance": "بدل السكن", "Transportation Allowance": "بدل المواصلات", "Phone Allowance": "بدل الهاتف",
			"Other Allowances": "بدلات أخرى", Bonus: "مكافأة", "Other Deduction": "استقطاع آخر", Overtime: "عمل إضافي", "Absence Deduction": "خصم غياب",
			"Unpaid Leave Deduction": "خصم إجازة بدون راتب", "Late Deduction": "خصم تأخير", "Penalty Deduction": "خصم جزاء", "Advance Recovery": "سداد سلفة",
			"Social Insurance (Employee Share)": "التأمينات الاجتماعية (حصة الموظف)", "Exit / Re-entry Visa Fee": "رسوم تأشيرة خروج وعودة",
			"e.invalid_credentials": "اسم المستخدم أو كلمة المرور غير صحيحة", "e.locked": "الحساب موقوف مؤقتاً. حاول بعد {minutes} دقيقة",
			"e.pending_approval": "حسابك بانتظار اعتماد الموارد البشرية", "e.inactive": "هذا الحساب غير نشط. تواصل مع الموارد البشرية",
			"e.device_pending": "هذا الجهاز جديد وبانتظار الاعتماد من الموارد البشرية", "e.device_blocked": "هذا الجهاز محظور",
			"e.bad_device": "تعذّر التعرف على الجهاز", "e.invalid_activation": "اسم المستخدم أو كود التفعيل غير صحيح",
			"e.password_too_short": "كلمة المرور يجب ألا تقل عن 8 أحرف", "e.password_too_simple": "كلمة المرور يجب أن تحتوي على حروف وأرقام",
			"e.bad_face": "لم يتم التقاط وجه صالح. أعد المحاولة", "e.bad_photo": "الصورة غير صالحة. أعد المحاولة",
			"e.invalid_token": "انتهت الجلسة. سجّل الدخول مرة أخرى", "e.session_expired": "انتهت الجلسة. سجّل الدخول مرة أخرى",
			"e.Face Mismatch": "الوجه غير مطابق للمسجل", "e.No Face": "لم يتم اكتشاف وجه", "e.Face Not Enrolled": "لا توجد بصمة وجه مسجلة لك",
			"e.Out Of Location": "أنت خارج موقع العمل", "e.No Location": "تعذّر الحصول على الموقع", "e.Weak GPS": "إشارة GPS ضعيفة. انتقل لمكان مفتوح وأعد المحاولة",
			"e.Unregistered Device": "جهاز غير مسجل", "e.Not Allowed": "غير مسموح لك بالتسجيل من التطبيق", "e.Too Soon": "حاول بعد دقيقة (حركة سابقة قريبة)",
			"e.date_out_of_range": "التاريخ خارج المدى المسموح", "e.missing_field": "أكمل الحقول المطلوبة", "e.bad_value": "قيمة غير صحيحة",
			"e.not_pending": "لا يمكن إلغاء طلب تمت مراجعته", "e.range_too_large": "الفترة طويلة جداً",
		},
		en: {
			app: "Amy Time", login: "Sign in", username: "Username", password: "Password",
			activate: "Activate my account", haveCode: "I have an activation code", back: "Back", code: "Activation code",
			newPassword: "New password", confirmPassword: "Confirm password", next: "Next", submit: "Submit",
			captureFace: "Capture face", faceHint: "Keep your face inside the circle and hold the phone still",
			noFace: "No clear face", moveCloser: "Move a little closer", holdStill: "Hold still... capturing",
			loadingFace: "Preparing face recognition...", cameraError: "Could not start the camera. Allow camera access and retry.",
			cancel: "Cancel", home: "Home", records: "My records", requests: "Requests", alerts: "Alerts", profile: "Profile",
			checkIn: "Check in", checkOut: "Check out", tapToPunch: "Tap to punch", wait: "One moment...",
			shift: "Shift", dayOff: "Day off", noShift: "No fixed shift", todayPunches: "Today's punches", none: "None",
			status: "Status", worked: "Worked hours", late: "Late", early: "Early leave", minutes: "min",
			getLocation: "Finding your location...", locDenied: "Location access was denied. Enable it in your browser settings.",
			locFail: "Could not get your location. Make sure GPS is on and retry.", needHttps: "Punching needs a secure connection (HTTPS).",
			punchOk: "{t} recorded at {time}", punchPending: "Sent for approval (outside the work location)",
			IN: "Check-in", OUT: "Check-out", reasonTitle: "You are outside the work location", reasonBody: "Distance {d} m. Write why you are punching from here; it will go for approval.",
			reason: "Reason", sendForApproval: "Send for approval", month: "Month", presentDays: "Present", absentDays: "Absent", lateDays: "Late",
			overtime: "Overtime", noRecords: "No records in this period", newRequest: "New request", myRequests: "My requests",
			type: "Request type", leave: "Leave", permission: "Permission", overtimeReq: "Overtime", checkout: "Forgot check-out", attendance: "Forgot check-in",
			justification: "Justification", leaveType: "Leave type", permType: "Permission type", justType: "Justification type", date: "Date", fromDate: "From date",
			toDate: "To date", fromTime: "From time", toTime: "To time", time: "Time", durationMin: "Duration (min)", notes: "Notes",
			requestSent: "Request sent", cancelReq: "Cancel request", noRequests: "No requests yet", noAlerts: "No notifications",
			updateFace: "Update face", faceEnrolled: "Face enrolled", faceNotEnrolled: "Face not enrolled",
			faceSent: "Face update request sent", faceSentApproved: "Face updated", faceDup: "Notice: the face matches another employee; HR will review",
			logout: "Sign out", language: "عربي", activated: "Activation request sent. HR will approve it and then you can sign in.",
			activatedAuto: "Your account is active. You can sign in now.", employeeNo: "Employee no.", department: "Department", retry: "Retry",
			Pending: "Pending", Approved: "Approved", Rejected: "Rejected", Cancelled: "Cancelled",
			Present: "Present", Late: "Late", Incomplete: "Incomplete", Absent: "Absent", "Off Day": "Off day", "On Leave": "On leave",
			Personal: "Personal", Work: "Work", Medical: "Medical", Assignment: "Assignment", "Work Mission": "Work mission", Training: "Training", Conference: "Conference",
			Annual: "Annual", Sick: "Sick", Marriage: "Marriage", Bereavement: "Bereavement", Maternity: "Maternity", Hajj: "Hajj", Unpaid: "Unpaid", Other: "Other",
			Absence: "Absence", "Early Leave": "Early leave", "Missing Punch": "Missing punch",
			Monday: "Monday", Tuesday: "Tuesday", Wednesday: "Wednesday", Thursday: "Thursday", Friday: "Friday", Saturday: "Saturday", Sunday: "Sunday",
			offline: "Cannot reach the server. Try again.", genericError: "Something went wrong", pay: "Pay & Leave", leaveBalance: "Leave balances", payslips: "Salary slips", noPayslips: "No salary slips yet",
			netPay: "Net pay", grossPay: "Gross", earnings: "Earnings", deductions: "Deductions", period: "Period", dayUnit: "days",
			attachCert: "Photo of the supporting document (JPG or PNG)", certNeeded: "This leave needs a supporting document", noBalanceTypes: "No balances",
			close: "Close", Paid: "Paid", Draft: "Draft", "e.not_found": "Not found", daysCharged: "{n} day(s)",
			"e.invalid_credentials": "Wrong username or password", "e.locked": "Account temporarily locked. Try again in {minutes} min",
			"e.pending_approval": "Your account is waiting for HR approval", "e.inactive": "This account is inactive. Contact HR",
			"e.device_pending": "This is a new device and is waiting for HR approval", "e.device_blocked": "This device is blocked",
			"e.bad_device": "Could not identify this device", "e.invalid_activation": "Wrong username or activation code",
			"e.password_too_short": "Password must be at least 8 characters", "e.password_too_simple": "Password must contain letters and numbers",
			"e.bad_face": "No valid face captured. Try again", "e.bad_photo": "The photo is not valid. Try again",
			"e.invalid_token": "Session ended. Please sign in again", "e.session_expired": "Session ended. Please sign in again",
			"e.Face Mismatch": "Face does not match the enrolled one", "e.No Face": "No face detected", "e.Face Not Enrolled": "You have no enrolled face",
			"e.Out Of Location": "You are outside the work location", "e.No Location": "Could not get your location", "e.Weak GPS": "Weak GPS signal. Move somewhere open and retry",
			"e.Unregistered Device": "Unregistered device", "e.Not Allowed": "You are not allowed to punch from the app", "e.Too Soon": "Try again in a minute (a recent punch exists)",
			"e.date_out_of_range": "Date is outside the allowed range", "e.missing_field": "Fill in the required fields", "e.bad_value": "Invalid value",
			"e.not_pending": "A reviewed request cannot be cancelled", "e.range_too_large": "The period is too long",
		},
	};
	let lang = LS.getItem("amy_lang") || ((navigator.language || "ar").toLowerCase().startsWith("en") ? "en" : "ar");
	const t = (key, vars) => {
		let s = (T[lang] && T[lang][key]) ?? T.en[key] ?? key;
		if (vars) for (const k in vars) s = s.replace(`{${k}}`, vars[k]);
		return s;
	};
	const applyLang = () => {
		document.documentElement.lang = lang;
		document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
		document.title = A.title || t("app");
	};
	const errText = (r) => {
		const key = `e.${r.error}`;
		if ((T[lang] && T[lang][key]) || T.en[key]) return t(key, r);
		if (r.error === "validation" && r.message) return r.message;
		return t("genericError");
	};

	/* ------------------------------------------------------------------ dom */
	const h = (tag, props, ...kids) => {
		const el = document.createElement(tag);
		for (const k in props || {}) {
			const v = props[k];
			if (v == null || v === false) continue;
			if (k === "class") el.className = v;
			else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
			else if (k === "html") el.innerHTML = v;
			else if (k in el && k !== "list") { try { el[k] = v; } catch (e) { el.setAttribute(k, v); } }
			else el.setAttribute(k, v === true ? "" : v);
		}
		for (const c of kids.flat()) {
			if (c == null || c === false) continue;
			el.append(c.nodeType ? c : document.createTextNode(String(c)));
		}
		return el;
	};
	const root = () => document.getElementById("app");
	const mount = (...nodes) => { const r = root(); r.replaceChildren(...nodes.flat().filter(Boolean)); };
	const svg = (d) => h("span", { html: `<svg viewBox="0 0 24 24" aria-hidden="true">${d}</svg>` });
	const ICONS = {
		home: '<path d="M3 11l9-8 9 8"/><path d="M5 10v10h14V10"/>',
		list: '<path d="M8 6h13M8 12h13M8 18h13"/><circle cx="4" cy="6" r="1"/><circle cx="4" cy="12" r="1"/><circle cx="4" cy="18" r="1"/>',
		doc: '<path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>',
		bell: '<path d="M6 16V11a6 6 0 0112 0v5l2 2H4z"/><path d="M10 21a2 2 0 004 0"/>',
		user: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0116 0"/>',
		wallet: '<rect x="3" y="6" width="18" height="13" rx="2"/><path d="M3 10h18M16 15h2"/>',
	};

	let toastTimer;
	const toast = (msg, kind = "") => {
		document.querySelectorAll(".toast").forEach((n) => n.remove());
		const n = h("div", { class: `toast ${kind}`, role: "status" }, msg);
		document.body.append(n);
		clearTimeout(toastTimer);
		toastTimer = setTimeout(() => n.remove(), 4500);
	};

	/* ------------------------------------------------------------------ state & api */
	const S = { token: LS.getItem("amy_token"), me: null, screen: "home", tab: "new", unread: 0, busy: false };
	const deviceId = () => {
		let id = LS.getItem("amy_device_id");
		if (!id) {
			id = (crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(16).slice(2)}-${Math.random().toString(16).slice(2)}`).replace(/[^A-Za-z0-9._:-]/g, "");
			LS.setItem("amy_device_id", id);
		}
		return id;
	};
	const platform = () => (navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || "web";

	async function api(method, body = {}) {
		const headers = { "Content-Type": "application/json", Accept: "application/json" };
		if (S.token) headers["X-Amy-Token"] = S.token;
		if (A.csrf) headers["X-Frappe-CSRF-Token"] = A.csrf;
		let res;
		try {
			res = await fetch(`/api/method/amy_time.api.${method}`, { method: "POST", headers, body: JSON.stringify(body), credentials: "same-origin" });
		} catch (e) {
			return { ok: false, error: "offline", offline: true };
		}
		let json = null;
		try { json = await res.json(); } catch (e) { /* non-JSON */ }
		const data = json && (json.message ?? json);
		if (!data || typeof data !== "object" || !("ok" in data)) return { ok: false, error: res.status === 429 ? "rate_limited" : "server" };
		if (!data.ok && (data.error === "invalid_token" || data.error === "session_expired")) {
			S.token = null; LS.removeItem("amy_token"); S.me = null; S.screen = "login";
		}
		return data;
	}
	const fail = (r) => toast(r.offline ? t("offline") : errText(r), "bad");

	/* ------------------------------------------------------------------ geolocation */
	function getPosition() {
		return new Promise((resolve, reject) => {
			if (!window.isSecureContext) return reject({ code: "https" });
			if (!navigator.geolocation) return reject({ code: "unsupported" });
			navigator.geolocation.getCurrentPosition(
				(p) => resolve({ latitude: p.coords.latitude, longitude: p.coords.longitude, accuracy: p.coords.accuracy }),
				(e) => reject({ code: e.code === 1 ? "denied" : "fail" }),
				{ enableHighAccuracy: true, timeout: 20000, maximumAge: 0 }
			);
		});
	}
	const geoMessage = (e) => (e.code === "https" ? t("needHttps") : e.code === "denied" ? t("locDenied") : t("locFail"));

	/* ------------------------------------------------------------------ face capture */
	const Face = {
		ready: null,
		load() {
			if (this.ready) return this.ready;
			const script = (src) => new Promise((res, rej) => { const s = document.createElement("script"); s.src = src; s.onload = res; s.onerror = rej; document.head.append(s); });
			this.ready = (async () => {
				if (!window.faceapi) await script(`${ASSETS}/vendor/face-api/face-api.js`);
				const base = `${ASSETS}/vendor/face-api/model`;
				await Promise.all([
					faceapi.nets.tinyFaceDetector.loadFromUri(base),
					faceapi.nets.faceLandmark68Net.loadFromUri(base),
					faceapi.nets.faceRecognitionNet.loadFromUri(base),
				]);
			})().catch((e) => { this.ready = null; throw e; });
			return this.ready;
		},
		/** Opens the camera and resolves with {descriptor, photo} once a steady face is seen, or null on cancel. */
		capture({ title }) {
			return new Promise((resolve) => {
				let stream = null, stopped = false, timer = null, good = 0;
				const video = h("video", { autoplay: true, playsInline: true, muted: true });
				video.setAttribute("playsinline", ""); video.muted = true;
				const hint = h("div", { class: "hint" }, t("loadingFace"));
				const cam = h("div", { class: "cam" }, video, h("div", { class: "ring" }), hint);
				const close = (result) => {
					if (stopped) return; stopped = true; clearTimeout(timer);
					if (stream) stream.getTracks().forEach((tr) => tr.stop());
					overlay.remove(); resolve(result);
				};
				const overlay = h("div", { class: "overlay" }, h("div", { class: "sheet stack" },
					h("h2", { style: "margin:0" }, title), cam,
					h("div", { class: "muted center" }, t("faceHint")),
					h("button", { class: "btn ghost", onclick: () => close(null) }, t("cancel"))));
				document.body.append(overlay);

				const snapshot = () => {
					const w = 480, ratio = video.videoHeight / video.videoWidth || 0.75;
					const c = document.createElement("canvas"); c.width = w; c.height = Math.round(w * ratio);
					const ctx = c.getContext("2d"); ctx.translate(w, 0); ctx.scale(-1, 1); ctx.drawImage(video, 0, 0, c.width, c.height);
					return c.toDataURL("image/jpeg", 0.82);
				};
				const opts = () => new faceapi.TinyFaceDetectorOptions({ inputSize: 320, scoreThreshold: 0.55 });
				const loop = async () => {
					if (stopped) return;
					try {
						const det = await faceapi.detectSingleFace(video, opts()).withFaceLandmarks().withFaceDescriptor();
						if (stopped) return;
						if (!det) { good = 0; cam.classList.remove("good"); hint.textContent = t("noFace"); }
						else {
							const frac = det.detection.box.width / video.videoWidth;
							if (frac < 0.28) { good = 0; cam.classList.remove("good"); hint.textContent = t("moveCloser"); }
							else {
								good++; cam.classList.add("good"); hint.textContent = t("holdStill");
								if (good >= 3) return close({ descriptor: Array.from(det.descriptor), photo: snapshot() });
							}
						}
					} catch (e) { /* keep trying */ }
					timer = setTimeout(loop, 220);
				};
				(async () => {
					try {
						await Face.load();
						stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user", width: { ideal: 640 }, height: { ideal: 480 } }, audio: false });
						if (stopped) { stream.getTracks().forEach((tr) => tr.stop()); return; }
						video.srcObject = stream; await video.play();
						hint.textContent = t("noFace"); loop();
					} catch (e) { toast(t("cameraError"), "bad"); close(null); }
				})();
			});
		},
	};

	/* ------------------------------------------------------------------ helpers */
	const pad = (n) => String(n).padStart(2, "0");
	const fmtTime = (s) => { if (!s) return "—"; const m = String(s).match(/(\d{1,2}):(\d{2})/); return m ? `${pad(m[1])}:${m[2]}` : s; };
	const fmtDT = (s) => (s ? `${String(s).slice(0, 10)} ${fmtTime(String(s).slice(11))}` : "—");
	const todayStr = () => { const d = new Date(); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; };
	const chipFor = (status) => ({ Approved: "ok", Paid: "ok", Present: "ok", Pending: "warn", Late: "warn", Incomplete: "warn", Rejected: "bad", Absent: "bad", Cancelled: "", "On Leave": "info", "Off Day": "" }[status] ?? "");
	const chip = (status) => h("span", { class: `chip ${chipFor(status)}` }, t(status || "none"));
	const field = (label, input) => h("label", { class: "f" }, h("span", null, label), input);
	const input = (props) => h("input", { class: "in", ...props });
	const withBusy = async (btn, fn) => {
		if (btn.disabled) return;
		const old = btn.textContent; btn.disabled = true; btn.replaceChildren(h("span", { class: "spin" }));
		try { return await fn(); } finally { btn.disabled = false; btn.textContent = old; }
	};
	const langBtn = () => h("button", { class: "link lang", onclick: () => { lang = lang === "ar" ? "en" : "ar"; LS.setItem("amy_lang", lang); applyLang(); render(); } }, t("language"));

	/* ------------------------------------------------------------------ screens: auth */
	function loginScreen() {
		const u = input({ type: "text", autocomplete: "username", autocapitalize: "none", value: LS.getItem("amy_last_user") || "" });
		const p = input({ type: "password", autocomplete: "current-password" });
		const btn = h("button", { class: "btn", type: "submit" }, t("login"));
		const form = h("form", { class: "card stack", onsubmit: (ev) => { ev.preventDefault(); withBusy(btn, async () => {
			const r = await api("login", { username: u.value.trim(), password: p.value, device_id: deviceId(), platform: platform(), user_agent: navigator.userAgent });
			if (!r.ok) return fail(r);
			S.token = r.token; LS.setItem("amy_token", r.token); LS.setItem("amy_last_user", u.value.trim());
			await boot();
		}); } }, field(t("username"), u), field(t("password"), p), btn);
		return h("div", { class: "auth" }, langBtn(), brand(), form,
			h("button", { class: "btn ghost", onclick: () => { S.screen = "activate"; render(); } }, t("haveCode")));
	}
	const brand = () => h("div", { class: "brand" }, h("img", { src: `${ASSETS}/images/logo.png`, alt: "" }), h("h1", null, A.title || t("app")));

	function activateScreen() {
		const u = input({ type: "text", autocapitalize: "none", autocomplete: "username" });
		const c = input({ type: "text", inputMode: "numeric", autocomplete: "one-time-code", maxLength: 6 });
		const p1 = input({ type: "password", autocomplete: "new-password" });
		const p2 = input({ type: "password", autocomplete: "new-password" });
		const btn = h("button", { class: "btn", type: "submit" }, t("captureFace"));
		const form = h("form", { class: "card stack", onsubmit: (ev) => { ev.preventDefault();
			if (p1.value !== p2.value) return toast(t("confirmPassword"), "bad");
			withBusy(btn, async () => {
				const cfg = await api("portal_config");
				let face = null;
				if (cfg.ok && cfg.face_required) { face = await Face.capture({ title: t("captureFace") }); if (!face) return; }
				const r = await api("activate", { username: u.value.trim(), code: c.value.trim(), password: p1.value, device_id: deviceId(), platform: platform(), user_agent: navigator.userAgent, descriptor: face && face.descriptor, photo: face && face.photo });
				if (!r.ok) return fail(r);
				toast(r.status === "Approved" ? t("activatedAuto") : t("activated"), "ok");
				if (r.duplicate) toast(t("faceDup"), "warn");
				LS.setItem("amy_last_user", u.value.trim()); S.screen = "login"; render();
			}); } },
			field(t("username"), u), field(t("code"), c), field(t("newPassword"), p1), field(t("confirmPassword"), p2), btn);
		return h("div", { class: "auth" }, langBtn(), brand(), form, h("button", { class: "btn ghost", onclick: () => { S.screen = "login"; render(); } }, t("back")));
	}

	/* ------------------------------------------------------------------ screens: app */
	let clockTimer, clockOffset = 0;
	function shell(title, body) {
		const me = S.me.employee;
		const tabs = [["home", "home", t("home")], ["records", "list", t("records")], ["requests", "doc", t("requests")], ["pay", "wallet", t("pay")], ["alerts", "bell", t("alerts")], ["profile", "user", t("profile")]];
		return [
			h("header", { class: "top" }, h("div", { class: "row" },
				h("div", null, h("h1", null, title), h("div", { class: "sub" }, me.full_name)),
				h("div", { class: "avatar" }, (me.full_name || "?").trim().charAt(0)))),
			h("main", null, body),
			h("nav", { class: "bar" }, tabs.map(([id, icon, label]) => h("button", { class: S.screen === id ? "on" : "", onclick: () => go(id) },
				svg(ICONS[icon]), label, id === "alerts" && S.unread ? h("i", { class: "dot" }) : null))),
		];
	}
	const go = (screen) => { S.screen = screen; render(); };

	function homeScreen() {
		const td = S.me.today;
		const next = td.next_log_type;
		const clock = h("div", { class: "t" }, "--:--:--");
		const date = h("div", { class: "d" });
		const tick = () => {
			const d = new Date(Date.now() + clockOffset);
			clock.textContent = `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
			date.textContent = d.toLocaleDateString(lang === "ar" ? "ar-SA" : "en-GB", { weekday: "long", day: "numeric", month: "long" });
		};
		tick(); clearInterval(clockTimer); clockTimer = setInterval(() => { if (document.body.contains(clock)) tick(); else clearInterval(clockTimer); }, 1000);

		const punchBtn = h("button", { class: `punch ${next === "OUT" ? "out" : ""}`, onclick: () => doPunch(punchBtn, next) },
			h("span", null, next === "OUT" ? t("checkOut") : t("checkIn"), h("small", null, t("tapToPunch"))));

		const shift = td.shift.is_off ? t("dayOff") : td.shift.start ? `${fmtTime(td.shift.start)} → ${fmtTime(td.shift.end)}` : t("noShift");
		const rec = td.record;
		return shell(A.title || t("app"), [
			h("section", { class: "card" }, h("div", { class: "clock" }, clock, date), h("div", { class: "punch-wrap" }, punchBtn),
				h("div", { class: "chips center", style: "justify-content:center" }, h("span", { class: "chip info" }, `${t("shift")}: ${shift}`), rec && rec.status ? chip(rec.status) : null)),
			rec ? h("section", { class: "card" }, h("div", { class: "tiles" },
				h("div", { class: "tile" }, h("b", null, fmtTime(rec.first_in && String(rec.first_in).slice(11))), h("span", null, t("IN"))),
				h("div", { class: "tile" }, h("b", null, fmtTime(rec.last_out && String(rec.last_out).slice(11))), h("span", null, t("OUT"))),
				h("div", { class: "tile" }, h("b", null, rec.worked_hours ?? 0), h("span", null, t("worked"))))) : null,
			h("section", { class: "card" }, h("h2", null, t("todayPunches")),
				td.punches.length ? h("ul", { class: "list" }, td.punches.map((p) => h("li", null, h("div", { class: "l" }, h("b", null, t(p.log_type)), h("span", { class: "muted" }, fmtTime(String(p.punch_time).slice(11)))), chip(p.status))))
					: h("div", { class: "empty" }, t("none"))),
		]);
	}

	async function doPunch(btn, logType) {
		const cfg = S.me.settings;
		await withBusy(btn, async () => {
			let pos = {};
			if (cfg.require_location || navigator.geolocation) {
				toast(t("getLocation"));
				try { pos = await getPosition(); }
				catch (e) { if (cfg.require_location) return toast(geoMessage(e), "bad"); }
			}
			let face = null;
			if (cfg.face_required) { face = await Face.capture({ title: t(logType === "OUT" ? "checkOut" : "checkIn") }); if (!face) return; }
			const send = (note) => api("punch", { log_type: logType, ...pos, descriptor: face && face.descriptor, photo: face && face.photo, note });
			let r = await send();
			if (!r.ok && r.needs_reason) {
				const note = await askReason(r.distance_m);
				if (!note) return;
				r = await send(note);
			}
			if (!r.ok) return fail(r);
			if (r.status === "Pending") toast(t("punchPending"), "warn");
			else toast(t("punchOk", { t: t(r.log_type), time: fmtTime(String(r.time).slice(11)) }), "ok");
			await refreshMe();
		});
	}
	function askReason(distance) {
		return new Promise((resolve) => {
			const ta = h("textarea", { class: "in", rows: 3 });
			const done = (v) => { overlay.remove(); resolve(v); };
			const overlay = h("div", { class: "overlay" }, h("div", { class: "sheet stack" },
				h("h2", { style: "margin:0" }, t("reasonTitle")), h("div", { class: "muted" }, t("reasonBody", { d: Math.round(distance || 0) })),
				field(t("reason"), ta),
				h("button", { class: "btn", onclick: () => { const v = ta.value.trim(); if (v) done(v); else ta.focus(); } }, t("sendForApproval")),
				h("button", { class: "btn ghost", onclick: () => done(null) }, t("cancel"))));
			document.body.append(overlay); ta.focus();
		});
	}

	/* records */
	async function recordsScreen() {
		const now = new Date();
		const state = S.recMonth || (S.recMonth = { y: now.getFullYear(), m: now.getMonth() });
		const first = `${state.y}-${pad(state.m + 1)}-01`;
		const last = new Date(state.y, state.m + 1, 0);
		const lastStr = `${state.y}-${pad(state.m + 1)}-${pad(last.getDate())}`;
		const r = await api("my_records", { from_date: first, to_date: lastStr });
		const shiftMonth = (d) => { const dt = new Date(state.y, state.m + d, 1); state.y = dt.getFullYear(); state.m = dt.getMonth(); render(); };
		const monthLabel = new Date(state.y, state.m, 1).toLocaleDateString(lang === "ar" ? "ar-SA" : "en-GB", { month: "long", year: "numeric" });
		const picker = h("div", { class: "card row", style: "display:flex;align-items:center;justify-content:space-between" },
			h("button", { class: "link", onclick: () => shiftMonth(-1) }, "‹"), h("b", null, monthLabel), h("button", { class: "link", onclick: () => shiftMonth(1) }, "›"));
		if (!r.ok) return shell(t("records"), [picker, h("div", { class: "card empty" }, r.offline ? t("offline") : errText(r), h("div", null, h("button", { class: "link", onclick: render }, t("retry"))))]);
		const sum = r.summary, by = sum.by_status;
		return shell(t("records"), [picker,
			h("div", { class: "card" }, h("div", { class: "tiles" },
				h("div", { class: "tile" }, h("b", null, (by.Present || 0) + (by.Late || 0)), h("span", null, t("presentDays"))),
				h("div", { class: "tile" }, h("b", null, by.Absent || 0), h("span", null, t("absentDays"))),
				h("div", { class: "tile" }, h("b", null, by.Late || 0), h("span", null, t("lateDays"))),
				h("div", { class: "tile" }, h("b", null, sum.worked_hours), h("span", null, t("worked"))),
				h("div", { class: "tile" }, h("b", null, sum.late_minutes), h("span", null, `${t("late")} (${t("minutes")})`)),
				h("div", { class: "tile" }, h("b", null, sum.overtime_minutes), h("span", null, `${t("overtime")} (${t("minutes")})`)))),
			h("div", { class: "card" }, r.records.length ? h("ul", { class: "list" }, r.records.map((d) => h("li", null,
				h("div", { class: "l" }, h("b", null, `${String(d.date).slice(8)} · ${d.weekday ? t(d.weekday) : ""}`),
					h("span", { class: "muted" }, `${fmtTime(d.first_in && String(d.first_in).slice(11))} → ${fmtTime(d.last_out && String(d.last_out).slice(11))}${d.late_minutes ? ` · ${t("late")} ${d.late_minutes}${t("minutes")}` : ""}`)),
				chip(d.status)))) : h("div", { class: "empty" }, t("noRecords")))]);
	}

	/* requests */
	const KINDS = ["leave", "permission", "overtimeReq", "checkout", "attendance", "justification"];
	const KIND_API = { leave: "leave", permission: "permission", overtimeReq: "overtime", checkout: "checkout", attendance: "attendance", justification: "justification" };
	const OPTIONS = {
		permission_type: ["Personal", "Work", "Medical", "Assignment", "Work Mission", "Training", "Conference"],
		justification_type: ["Late", "Absence", "Early Leave", "Missing Punch", "Other"],
	};
	const select = (opts) => h("select", { class: "in" }, opts.map((o) => h("option", { value: o }, t(o))));
	async function requestsScreen() {
		const tabs = h("div", { class: "tabs" },
			["new", "mine"].map((id) => h("button", { class: S.tab === id ? "on" : "", onclick: () => { S.tab = id; render(); } }, t(id === "new" ? "newRequest" : "myRequests"))));
		if (S.tab === "new") {
			if (!S.leave) { const x = await api("my_leave"); S.leave = x.ok ? x.types : []; }
			return shell(t("requests"), [tabs, newRequestForm()]);
		}
		const r = await api("my_requests");
		if (!r.ok) return shell(t("requests"), [tabs, h("div", { class: "card empty" }, r.offline ? t("offline") : errText(r))]);
		const label = { leave: "leave", permission: "permission", overtime: "overtimeReq", checkout: "checkout", attendance: "attendance", justification: "justification" };
		const detail = (q) => [q.leave_type && t(q.leave_type), q.permission_type && t(q.permission_type), q.justification_type && t(q.justification_type),
			q.from_date && `${q.from_date} → ${q.to_date}`, q.days && t("daysCharged", { n: q.days }), q.date, q.from_time && `${fmtTime(q.from_time)}–${fmtTime(q.to_time)}`, q.time && fmtTime(q.time), q.minutes && `${q.minutes} ${t("minutes")}`].filter(Boolean).join(" · ");
		return shell(t("requests"), [tabs, h("div", { class: "card" }, r.requests.length ? h("ul", { class: "list" }, r.requests.map((q) => h("li", null,
			h("div", { class: "l" }, h("b", null, t(label[q.type])), h("span", { class: "muted" }, detail(q)), q.rejection_reason ? h("span", { class: "muted" }, q.rejection_reason) : null),
			h("div", { class: "stack", style: "align-items:flex-end" }, chip(q.status),
				q.status === "Pending" ? h("button", { class: "link", onclick: async () => { const x = await api("cancel_request", { request_type: q.type, name: q.name }); if (!x.ok) return fail(x); render(); } }, t("cancelReq")) : null)))) : h("div", { class: "empty" }, t("noRequests")))]);
	}
	/* phone photos are several MB: scale to 1600px JPEG before upload */
	const shrinkImage = (file) => new Promise((resolve) => {
		const img = new Image(), url = URL.createObjectURL(file);
		img.onload = () => {
			const k = Math.min(1, 1600 / Math.max(img.width, img.height));
			const c = document.createElement("canvas"); c.width = Math.round(img.width * k); c.height = Math.round(img.height * k);
			c.getContext("2d").drawImage(img, 0, 0, c.width, c.height); URL.revokeObjectURL(url);
			resolve(c.toDataURL("image/jpeg", 0.8));
		};
		img.onerror = () => { URL.revokeObjectURL(url); resolve(null); };
		img.src = url;
	});
	function newRequestForm() {
		const kind = h("select", { class: "in" }, KINDS.map((k) => h("option", { value: k }, t(k))));
		kind.value = S.reqKind || "leave";
		const box = h("div", { class: "stack" });
		const today = todayStr();
		const f = {};
		const build = () => {
			S.reqKind = kind.value; box.replaceChildren();
			const k = kind.value;
			const add = (key, label, el) => { f[key] = el; box.append(field(label, el)); };
			const date = (def = today) => input({ type: "date", value: def });
			const note = (req) => h("textarea", { class: "in", rows: 3, required: !!req });
			Object.keys(f).forEach((x) => delete f[x]);
			if (k === "leave") {
				const types = S.leave || [];
				const sel = h("select", { class: "in" }, types.map((o) => h("option", { value: o.name }, t(o.name) + (o.balance_based ? ` (${o.balance} ${t("dayUnit")})` : ""))));
				add("leave_type", t("leaveType"), sel); add("from_date", t("fromDate"), date()); add("to_date", t("toDate"), date());
				const file = input({ type: "file", accept: "image/jpeg,image/png" });
				const fileField = field(t("attachCert"), file); fileField.hidden = true; box.append(fileField); f.attachment = file;
				const sync = () => { const o = types.find((x) => x.name === sel.value); fileField.hidden = !(o && o.requires_attachment); };
				sel.addEventListener("change", sync); sync();
				add("reason", t("notes"), note());
			}
			if (k === "permission") { add("permission_type", t("permType"), select(OPTIONS.permission_type)); add("date", t("date"), date()); add("from_time", t("fromTime"), input({ type: "time" })); add("to_time", t("toTime"), input({ type: "time" })); add("reason", t("reason"), note()); }
			if (k === "overtimeReq") { add("date", t("date"), date()); add("minutes", t("durationMin"), input({ type: "number", min: 1, max: 1440, inputMode: "numeric" })); add("reason", t("notes"), note()); }
			if (k === "checkout" || k === "attendance") { add("date", t("date"), date()); add("time", t("time"), input({ type: "time" })); add("reason", t("reason"), note(true)); }
			if (k === "justification") { add("justification_type", t("justType"), select(OPTIONS.justification_type)); add("date", t("date"), date()); add("reason", t("reason"), note(true)); }
		};
		kind.addEventListener("change", build); build();
		const btn = h("button", { class: "btn", type: "submit" }, t("submit"));
		return h("form", { class: "card stack", onsubmit: (ev) => { ev.preventDefault(); withBusy(btn, async () => {
			const body = { request_type: KIND_API[kind.value] };
			for (const key in f) {
				if (f[key].type === "file") { if (f[key].files[0] && !f[key].closest("label").hidden) body[key] = await shrinkImage(f[key].files[0]); }
				else body[key] = f[key].value;
			}
			const r = await api("submit_request", body);
			if (!r.ok) return fail(r);
			toast(t("requestSent"), "ok"); S.leave = null; S.tab = "mine"; render();
		}); } }, field(t("type"), kind), box, btn);
	}

	/* pay & leave */
	const money = (n) => Number(n || 0).toLocaleString(lang === "ar" ? "ar-EG" : "en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
	async function payScreen() {
		const [lv, ps] = await Promise.all([api("my_leave"), api("my_payslips")]);
		if (!ps.ok) return shell(t("pay"), h("div", { class: "card empty" }, ps.offline ? t("offline") : errText(ps)));
		const balances = (lv.ok ? lv.types : []).filter((x) => x.balance_based);
		const open = async (name) => {
			const r = await api("my_payslip", { name }); if (!r.ok) return fail(r);
			const sum = (type) => r.lines.filter((l) => l.type === type);
			const rows = (list) => list.map((l) => h("li", null, h("div", { class: "l" }, h("span", null, t(l.component))), h("b", null, money(l.amount))));
			const done = () => overlay.remove();
			const overlay = h("div", { class: "overlay", onclick: (e) => { if (e.target === overlay) done(); } }, h("div", { class: "sheet stack" },
				h("h3", null, `${r.payslip.start_date} → ${r.payslip.end_date}`),
				h("div", { class: "muted" }, t("earnings")), h("ul", { class: "list" }, rows(sum("Earning"))),
				h("div", { class: "muted" }, t("deductions")), h("ul", { class: "list" }, rows(sum("Deduction"))),
				h("ul", { class: "list" }, h("li", null, h("b", null, t("netPay")), h("b", null, money(r.payslip.net_pay)))),
				h("button", { class: "btn ghost", onclick: done }, t("close"))));
			document.body.append(overlay);
		};
		return shell(t("pay"), [
			h("div", { class: "card" }, h("h3", null, t("leaveBalance")), balances.length ? h("ul", { class: "list" }, balances.map((b) => h("li", null,
				h("div", { class: "l" }, h("b", null, t(b.name))), h("b", null, `${b.balance} ${t("dayUnit")}`)))) : h("div", { class: "empty" }, t("noBalanceTypes"))),
			h("div", { class: "card" }, h("h3", null, t("payslips")), ps.payslips.length ? h("ul", { class: "list" }, ps.payslips.map((p) => h("li", { onclick: () => open(p.name), style: "cursor:pointer" },
				h("div", { class: "l" }, h("b", null, String(p.end_date).slice(0, 7)), h("span", { class: "muted" }, `${t("netPay")} ${money(p.net_pay)}`)), chip(p.status)))) : h("div", { class: "empty" }, t("noPayslips"))),
		]);
	}

	/* alerts */
	async function alertsScreen() {
		const r = await api("notifications");
		S.unread = 0; LS.setItem("amy_seen", String(Date.now()));
		if (!r.ok) return shell(t("alerts"), h("div", { class: "card empty" }, r.offline ? t("offline") : errText(r)));
		return shell(t("alerts"), h("div", { class: "card" }, r.notifications.length ? h("ul", { class: "list" }, r.notifications.map((n) => h("li", null,
			h("div", { class: "l" }, h("b", null, n.title), h("span", null, n.message), h("span", { class: "muted" }, fmtDT(n.posted_on)))))) : h("div", { class: "empty" }, t("noAlerts"))));
	}

	/* profile */
	function profileScreen() {
		const me = S.me.employee;
		const faceBtn = h("button", { class: "btn" }, t("updateFace"));
		faceBtn.onclick = () => withBusy(faceBtn, async () => {
			const face = await Face.capture({ title: t("updateFace") }); if (!face) return;
			const r = await api("update_face", { descriptor: face.descriptor, photo: face.photo });
			if (!r.ok) return fail(r);
			toast(r.status === "Approved" ? t("faceSentApproved") : t("faceSent"), "ok");
			if (r.duplicate) toast(t("faceDup"), "warn");
			await refreshMe();
		});
		return shell(t("profile"), [
			h("div", { class: "card" }, h("ul", { class: "list" },
				h("li", null, h("span", { class: "muted" }, t("username")), h("b", null, me.username)),
				me.employee_no ? h("li", null, h("span", { class: "muted" }, t("employeeNo")), h("b", null, me.employee_no)) : null,
				me.department ? h("li", null, h("span", { class: "muted" }, t("department")), h("b", null, me.department)) : null,
				h("li", null, h("span", { class: "muted" }, t("status")), h("span", { class: `chip ${me.face_status === "Enrolled" ? "ok" : "warn"}` }, me.face_status === "Enrolled" ? t("faceEnrolled") : t("faceNotEnrolled"))))),
			h("div", { class: "card stack" }, S.me.settings.face_required ? faceBtn : null,
				h("button", { class: "btn ghost", onclick: () => { lang = lang === "ar" ? "en" : "ar"; LS.setItem("amy_lang", lang); applyLang(); render(); } }, t("language")),
				h("button", { class: "btn danger", onclick: async () => { await api("logout"); S.token = null; LS.removeItem("amy_token"); S.me = null; S.screen = "login"; render(); } }, t("logout"))),
		]);
	}

	/* ------------------------------------------------------------------ boot / render */
	async function refreshMe() {
		const r = await api("me");
		if (r.ok) {
			S.me = r;
			clockOffset = new Date(String(r.server_time).replace(" ", "T")).getTime() - Date.now();
			if (Number.isNaN(clockOffset)) clockOffset = 0;
			A.title = r.settings.portal_title || A.title;
			applyLang();
			const n = await api("notifications");
			if (n.ok) {
				const seen = Number(LS.getItem("amy_seen") || 0);
				S.unread = n.notifications.filter((x) => new Date(String(x.posted_on).replace(" ", "T")).getTime() > seen).length;
			}
		} else if (!S.token) { S.screen = "login"; }
		else fail(r);
		render();
	}
	async function boot() { S.screen = "home"; await refreshMe(); }

	let renderSeq = 0;
	async function render() {
		const seq = ++renderSeq;
		if (!S.token || !S.me) {
			if (S.token && !S.me) { mount(h("div", { class: "boot" }, h("span", { class: "spin dark" }))); return; }
			mount(S.screen === "activate" ? activateScreen() : loginScreen()); return;
		}
		mount(h("div", { class: "boot" }, h("span", { class: "spin dark" })));
		let nodes;
		const screens = { home: homeScreen, records: recordsScreen, requests: requestsScreen, pay: payScreen, alerts: alertsScreen, profile: profileScreen };
		try { nodes = await (screens[S.screen] || homeScreen)(); } catch (e) { console.error(e); nodes = S.me ? shell(t("app"), h("div", { class: "card empty" }, t("genericError"))) : null; }
		if (seq !== renderSeq) return;
		if (!nodes || !S.token || !S.me) { if (!S.token) S.screen = "login"; return render(); }  // session ended while loading
		mount(nodes);
	}

	applyLang();
	if (S.token) { mount(h("div", { class: "boot" }, h("span", { class: "spin dark" }))); refreshMe(); } else { S.screen = "login"; render(); }
})();
