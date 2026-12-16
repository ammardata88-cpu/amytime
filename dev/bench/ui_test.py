import sys, json, os
from playwright.sync_api import sync_playwright
PORT, HOST, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
errs = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", f"--host-resolver-rules=MAP {HOST} 127.0.0.1"], headless=True)
    ctx = b.new_context(viewport={"width": 1366, "height": 850}, locale="ar")
    pg = ctx.new_page()
    pg.on("console", lambda m: errs.append(("console." + m.type, m.text)) if m.type in ("error",) else None)
    pg.on("response", lambda r: errs.append(("HTTP%d" % r.status, r.url)) if r.status >= 400 and "gvt1" not in r.url else None)
    pg.on("pageerror", lambda e: errs.append(("pageerror", str(e))))
    base = f"http://{HOST}:{PORT}"
    pg.goto(base + "/login"); 
    pg.request.post(base + "/api/method/login", data={"usr": "Administrator", "pwd": "admin"})
    pg.goto(base + "/amy-hr"); pg.wait_for_selector(".nav", timeout=15000)
    pg.wait_for_selector(".tile", timeout=10000)
    pg.screenshot(path=f"{OUT}/1_dashboard.png")
    print("dashboard tiles:", pg.locator(".tile").count(), "| dir:", pg.evaluate("document.documentElement.dir"))
    pg.goto(base + "/amy-hr#/list/Amy Employee"); pg.wait_for_selector("table", timeout=10000)
    pg.screenshot(path=f"{OUT}/2_list.png")
    print("employee rows:", pg.locator("tbody tr.click").count())
    pg.locator("tbody tr.click").first.click(); pg.wait_for_selector(".grid .fld", timeout=10000)
    pg.wait_for_timeout(800)
    pg.screenshot(path=f"{OUT}/3_form.png", full_page=True)
    print("form fields:", pg.locator(".fld").count(), "| buttons:", [x.inner_text() for x in pg.locator(".head button, .head a.btn").all()][:12])
    # edit + save
    inp = pg.locator(".fld input[type=text]").first
    pg.goto(base + "/amy-hr#/new/Amy Leave Request"); pg.wait_for_selector(".grid .fld", timeout=10000)
    pg.screenshot(path=f"{OUT}/4_new_leave.png")
    # link autocomplete
    link = pg.locator(".ac input").first; link.click(); pg.wait_for_selector(".ac .menu div", timeout=8000)
    print("autocomplete options:", pg.locator(".ac .menu div").count())
    pg.locator(".ac .menu div").first.dispatch_event("mousedown")
    pg.wait_for_timeout(900)
    print("employee_name filled:", pg.evaluate("[...document.querySelectorAll('.fld')].map(f=>[f.querySelector('label')?.textContent, f.querySelector('input')?.value]).filter(x=>x[1]).slice(0,4)"))
    pg.goto(base + "/amy-hr#/report/Amy Leave Balance"); pg.wait_for_selector(".tbl-wrap, .empty", timeout=10000); pg.wait_for_timeout(600)
    pg.screenshot(path=f"{OUT}/5_report.png")
    pg.goto(base + "/amy-hr#/single/Amy HR Settings"); pg.wait_for_selector(".grid .fld", timeout=10000)
    pg.screenshot(path=f"{OUT}/6_settings.png", full_page=True)
    pg.goto(base + "/amy-hr#/list/Amy Payroll Run"); pg.wait_for_selector("table", timeout=10000)
    pg.locator("tbody tr.click").first.click(); pg.wait_for_selector(".grid .fld", timeout=10000); pg.wait_for_timeout(500)
    pg.screenshot(path=f"{OUT}/7_payroll.png", full_page=True)
    print("payroll buttons:", [x.inner_text() for x in pg.locator(".head button").all()])
    # english + mobile
    pg.evaluate("localStorage.setItem('amyhr_lang','en')"); pg.goto(base + "/amy-hr?x=1#/dashboard"); pg.wait_for_selector(".tile"); 
    pg.set_viewport_size({"width": 390, "height": 800}); pg.wait_for_timeout(400)
    pg.screenshot(path=f"{OUT}/8_mobile_en.png")
    print("dir en:", pg.evaluate("document.documentElement.dir"))
    b.close()
print("JS errors:", errs)
