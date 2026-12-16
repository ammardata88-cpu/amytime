import requests, json, sys, re
PORT, HOST = sys.argv[1], sys.argv[2]
B = f"http://localhost:{PORT}"
fails = []
def ok(name, cond, extra=""):
    print(("OK   " if cond else "FAIL ") + name, extra if not cond or extra else "")
    if not cond: fails.append(name)
def session(usr, pwd):
    s = requests.Session(); s.headers["Host"] = HOST
    r = s.post(B + "/api/method/login", json={"usr": usr, "pwd": pwd}); 
    if r.status_code != 200: return None, None
    html = s.get(B + "/amy-hr").text
    m = re.search(r'csrf:\s*"([^"]+)"', html)
    return s, (m.group(1) if m else None)
def call(s, csrf, fn, **kw):
    r = s.post(B + "/api/method/amy_time.admin_api." + fn, json=kw, headers={"X-Frappe-CSRF-Token": csrf or ""})
    try: j = r.json()
    except Exception: j = {}
    return r.status_code, j.get("message"), j
s, csrf = session("Administrator", "admin")
ok("admin login + page csrf", bool(s and csrf))
st, boot, _ = call(s, csrf, "bootstrap", lang="ar")
ok("bootstrap", st == 200 and boot and boot["groups"], str(st))
alld = [i["doctype"] for g in boot["groups"] for i in g["items"]]
print("   doctypes in menu:", len(alld), "reports:", len(boot["reports"]), "groups:", [g["label"] for g in boot["groups"]])
ok("labels translated (ar)", any("؀" <= ch <= "ۿ" for ch in boot["groups"][0]["label"]), boot["groups"][0]["label"])
_, boot_en, _ = call(s, csrf, "bootstrap", lang="en")
ok("english labels", boot_en["groups"][0]["label"] == "People")
bad = []
for dt in alld:
    st, m, j = call(s, csrf, "meta", doctype=dt, lang="ar")
    if st != 200: bad.append((dt, "meta", st)); continue
    if not m["single"]:
        st, l, j = call(s, csrf, "list_docs", doctype=dt, page=1, page_size=5)
        if st != 200: bad.append((dt, "list", st, str(j)[:200])); continue
        if l["rows"]:
            st, g, j = call(s, csrf, "get_doc", doctype=dt, name=l["rows"][0]["name"])
            if st != 200: bad.append((dt, "get", st))
        st, n, j = call(s, csrf, "new_doc", doctype=dt)
        if st != 200: bad.append((dt, "new", st, str(j)[:200]))
    else:
        st, g, j = call(s, csrf, "get_doc", doctype=dt, name=dt)
        if st != 200: bad.append((dt, "get single", st, str(j)[:200]))
ok("meta/list/get/new for every doctype", not bad, str(bad[:6]))
st, d, j = call(s, csrf, "dashboard")
ok("dashboard", st == 200 and d["tiles"], str([t["key"] for t in d["tiles"]]))
for r in boot["reports"]:
    st, rm, j = call(s, csrf, "report_meta", name=r["name"])
    vals = {f["fieldname"]: f["default"] for f in rm["filters"] if f.get("default") is not None} if st == 200 else {}
    st2, res, j2 = call(s, csrf, "run_report", name=r["name"], filters=json.dumps(vals))
    ok("report " + r["name"], st == 200 and st2 == 200 and "columns" in res, str(j2)[:200] if st2 != 200 else f"{len(res['rows'])} rows")

# CRUD on a real record
st, e, j = call(s, csrf, "save_doc", doctype="Amy Employee", doc=json.dumps({"full_name": "Admin Portal Test", "nationality": "Egyptian", "date_of_joining": "2025-01-01", "allow_app": 0}))
ok("create employee", st == 200 and e and e["doc"]["name"], str(j)[:300])
emp = e["doc"]
emp["job_title"] = "Tester" if "job_title" in emp else emp.get("job_title")
emp["full_name"] = "Admin Portal Test 2"
st, e2, j = call(s, csrf, "save_doc", doctype="Amy Employee", doc=json.dumps(emp))
ok("update employee", st == 200 and e2["doc"]["full_name"] == "Admin Portal Test 2", str(j)[:300])
stale = dict(emp); stale["full_name"] = "stale"
st, _, j = call(s, csrf, "save_doc", doctype="Amy Employee", doc=json.dumps(stale))
ok("stale edit rejected (timestamp)", st >= 400, str(st))
st, o, j = call(s, csrf, "employee_overview", employee=emp["name"])
ok("employee overview", st == 200 and "leave" in o, str(j)[:200])
st, t, j = call(s, csrf, "link_titles", pairs=json.dumps([["Amy Employee", emp["name"]]]))
ok("link titles", st == 200 and t.get(f"Amy Employee::{emp['name']}") == "Admin Portal Test 2", str(t))
st, f, j = call(s, csrf, "fetch_fields", doctype="Amy Employee", name=emp["name"], fields=json.dumps(["full_name", "nationality"]))
ok("fetch fields", st == 200 and f.get("full_name") == "Admin Portal Test 2", str(f))
st, sr, j = call(s, csrf, "search_link", doctype="Amy Employee", txt="Admin Portal")
ok("search_link", st == 200 and any(x["value"] == emp["name"] for x in sr), str(sr)[:150])
st, _, j = call(s, csrf, "search_link", doctype="DocType", txt="x")
ok("search_link blocks other doctypes", st >= 400)
st, _, j = call(s, csrf, "get_doc", doctype="User", name="Administrator")
ok("cannot read non-Amy doctype", st >= 400)
st, _, j = call(s, csrf, "list_docs", doctype="User")
ok("cannot list non-Amy doctype", st >= 400)
# action + status change
st, a, j = call(s, csrf, "run_action", doctype="Amy Employee", name=emp["name"], method="regenerate_activation_code")
ok("run_action regenerate code", st == 200, str(j)[:250])
st, _, j = call(s, csrf, "run_action", doctype="Amy Employee", name=emp["name"], method="leave_summary")
ok("unregistered action refused", st >= 400)
st, _, j = call(s, csrf, "run_action", doctype="Amy Employee", name=emp["name"], method="__init__")
ok("dunder action refused", st >= 400)
st, _, j = call(s, csrf, "run_action", doctype="Amy Salary Slip", name="x", status="Paid")
ok("blocked status refused", st >= 400)
# contract so the payroll run has someone to pay
st, sset, _ = call(s, csrf, "list_docs", doctype="Amy Salary Structure", page=1, page_size=1)
st, c, j = call(s, csrf, "new_doc", doctype="Amy Employment Contract", defaults=json.dumps({"employee": emp["name"]}))
cd = c["doc"]; cd.update({"start_date": "2026-01-01", "contract_type": "Open Ended", "salary_structure": sset["rows"][0]["name"]})
st, dr, j = call(s, csrf, "call_draft", doctype="Amy Employment Contract", doc=json.dumps(cd), method="fill_from_structure", args=json.dumps({"basic": 7000}))
ok("draft fill_from_structure", st == 200 and len(dr["doc"]["lines"]) >= 2, str(j)[:300])
cd = dr["doc"]
st, c2, j = call(s, csrf, "save_doc", doctype="Amy Employment Contract", doc=json.dumps(cd))
ok("create contract", st == 200, str(j)[:300])
if st == 200:
    st, c3, j = call(s, csrf, "run_action", doctype="Amy Employment Contract", name=c2["doc"]["name"], status="Active")
    ok("activate contract via status", st == 200 and c3["doc"]["status"] == "Active", str(j)[:300])
# payroll run actions via API
st, r, j = call(s, csrf, "save_doc", doctype="Amy Payroll Run", doc=json.dumps({"year": 2037, "month": "5"}))
ok("create payroll run", st == 200, str(j)[:300])
if st == 200:
    name = r["doc"]["name"]
    st, g, j = call(s, csrf, "run_action", doctype="Amy Payroll Run", name=name, method="generate_slips")
    ok("payroll generate via API", st == 200, str(j)[:300] + " " + str(g and g.get("result")))
    st, g, j = call(s, csrf, "run_action", doctype="Amy Payroll Run", name=name, method="approve")
    ok("payroll approve via API", st == 200, str(j)[:300])
    st, g, j = call(s, csrf, "run_action", doctype="Amy Payroll Run", name=name, method="mark_paid")
    ok("payroll paid via API", st == 200 and g["doc"]["status"] == "Paid", str(j)[:300])
# leave request: create + approve via status
st, lr, j = call(s, csrf, "save_doc", doctype="Amy Leave Request", doc=json.dumps({"employee": emp["name"], "leave_type": "Marriage Leave", "from_date": "2037-06-01", "to_date": "2037-06-03"}))
ok("create leave request", st == 200, str(j)[:300])
if st == 200:
    st, a, j = call(s, csrf, "run_action", doctype="Amy Leave Request", name=lr["doc"]["name"], status="Approved")
    ok("approve leave via status", st == 200 and a["doc"]["status"] == "Approved", str(j)[:300])
# delete
st, _, j = call(s, csrf, "delete_doc", doctype="Amy Leave Request", name=lr["doc"]["name"]) if st == 200 else (0, 0, 0)
print("   delete leave:", st)

# permission model
import subprocess
print("FAILS:", fails)
