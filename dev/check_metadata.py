#!/usr/bin/env python3
"""Static consistency checks that run without Frappe.

1. Every DocType JSON is valid, field_order matches fields, Link / Table targets exist.
2. Python code that creates or queries Amy DocTypes only uses field names that exist.
3. Every DocType has a controller class named after it; whitelisted doc methods exist.
4. Translation CSV rows are well formed.

Exit code is non-zero on any problem.
"""

from __future__ import annotations

import ast
import csv
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, "amy_time")
EXTERNAL = {"Employee", "Company", "Cost Center", "Account", "Employee Checkin", "User", "Role", "File"}
META_KEYS = {"doctype", "name", "creation", "modified", "owner", "modified_by", "docstatus", "idx", "parent",
			 "parenttype", "parentfield", "status"}  # status handled per-doctype below
LAYOUT = {"Section Break", "Column Break", "Tab Break"}
problems: list[str] = []


def bad(msg: str) -> None:
	problems.append(msg)


# ---------------------------------------------------------------- 1. DocType JSON
doctypes: dict[str, dict] = {}
for path in sorted(glob.glob(os.path.join(APP, "amy_time", "doctype", "*", "*.json"))):
	with open(path, encoding="utf-8") as fh:
		d = json.load(fh)
	doctypes[d["name"]] = d
	names = [f["fieldname"] for f in d["fields"]]
	if names != d["field_order"]:
		bad(f"{d['name']}: field_order differs from fields")
	if len(set(names)) != len(names):
		bad(f"{d['name']}: duplicate fieldnames")
	for f in d["fields"]:
		if f["fieldtype"] in ("Link", "Table") and f.get("options"):
			target = f["options"]
			if target not in doctypes and target not in EXTERNAL and not target.startswith("Amy "):
				bad(f"{d['name']}.{f['fieldname']}: unknown link target {target}")
		if f["fieldtype"] == "Select" and not f.get("options"):
			bad(f"{d['name']}.{f['fieldname']}: Select without options")
		if f["fieldtype"] == "Image" and f.get("options") not in names:
			bad(f"{d['name']}.{f['fieldname']}: Image options must name an Attach Image field")
		if f.get("fetch_from"):
			link = f["fetch_from"].split(".")[0]
			if link not in names:
				bad(f"{d['name']}.{f['fieldname']}: fetch_from uses missing link field {link}")
	if d.get("title_field") and d["title_field"] not in names:
		bad(f"{d['name']}: title_field {d['title_field']} missing")
	if d.get("sort_field") not in (None, "creation", "modified") and d["sort_field"] not in names:
		bad(f"{d['name']}: sort_field {d['sort_field']} missing")

# second pass for Amy link targets that appear later alphabetically
for d in doctypes.values():
	for f in d["fields"]:
		if f["fieldtype"] in ("Link", "Table") and (f.get("options") or "").startswith("Amy "):
			if f["options"] not in doctypes:
				bad(f"{d['name']}.{f['fieldname']}: link target {f['options']} is not defined")

fields_of = {n: {f["fieldname"] for f in d["fields"] if f["fieldtype"] not in LAYOUT} for n, d in doctypes.items()}

# ---------------------------------------------------------------- 2. python field usage
QUERY_FUNCS = {"get_value", "get_all", "get_list", "set_value", "exists", "get_cached_doc", "get_doc"}


def literal_keys(node):
	if isinstance(node, ast.Dict):
		return [k.value for k in node.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)]
	return []


def literal_list(node):
	if isinstance(node, (ast.List, ast.Tuple)):
		return [e.value for e in node.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
	if isinstance(node, ast.Constant) and isinstance(node.value, str):
		return [node.value]
	return []


def check_fields(doctype: str, keys, where: str) -> None:
	if doctype not in fields_of:
		return
	allowed = fields_of[doctype] | META_KEYS
	for k in keys:
		base = re.split(r"[\s(,]", k.strip().replace("`", ""))[0]
		if base in ("*", "count", "distinct", "sum", "max", "min", "avg") or "." in base or base.startswith("tab"):
			continue
		if base not in allowed:
			bad(f"{where}: '{base}' is not a field of {doctype}")


for path in glob.glob(os.path.join(APP, "**", "*.py"), recursive=True):
	if "/tests/" in path:
		continue
	rel = os.path.relpath(path, ROOT)
	tree = ast.parse(open(path, encoding="utf-8").read(), path)
	for node in ast.walk(tree):
		# frappe.get_doc({...,"doctype": "Amy X", ...})
		if isinstance(node, ast.Dict):
			pairs = {k.value: v for k, v in zip(node.keys, node.values, strict=True) if isinstance(k, ast.Constant) and isinstance(k.value, str)}
			dt = pairs.get("doctype")
			if isinstance(dt, ast.Constant) and isinstance(dt.value, str) and dt.value in doctypes:
				check_fields(dt.value, [k for k in pairs if k != "doctype"], f"{rel}:{node.lineno}")
		if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in QUERY_FUNCS:
			if not node.args or not isinstance(node.args[0], ast.Constant) or node.args[0].value not in doctypes:
				continue
			dt = node.args[0].value
			where = f"{rel}:{node.lineno}"
			fn = node.func.attr
			if fn in ("get_value", "get_all", "get_list"):
				if len(node.args) > 1 and fn == "get_value":
					check_fields(dt, literal_keys(node.args[1]), where)
					if len(node.args) > 2:
						check_fields(dt, literal_list(node.args[2]), where)
				for kw in node.keywords:
					if kw.arg == "filters":
						check_fields(dt, literal_keys(kw.value), where)
					if kw.arg == "fields":
						check_fields(dt, literal_list(kw.value), where)
					if kw.arg == "pluck":
						check_fields(dt, literal_list(kw.value), where)
			if fn == "exists" and len(node.args) > 1:
				check_fields(dt, literal_keys(node.args[1]), where)
			if fn == "set_value" and len(node.args) > 2:
				check_fields(dt, literal_keys(node.args[2]) or literal_list(node.args[2])[:1], where)

# attribute access on documents, e.g. settings.<field>, emp.<field>, doc.<field>
ATTR_RECEIVERS = {
	"Amy Time Settings": {"settings", "s"},
	"Amy HR Settings": {"settings", "s"},
}


def settings_doctype(path: str) -> str:
	"""`settings` means HR Settings inside the hr_* modules and the HR Settings controller."""
	base = os.path.basename(path)
	return "Amy HR Settings" if base.startswith("hr_") or base in ("amy_hr_settings.py", "seed.py") else "Amy Time Settings"

for path in glob.glob(os.path.join(APP, "**", "*.py"), recursive=True):
	if "/tests/" in path:
		continue
	rel = os.path.relpath(path, ROOT)
	tree = ast.parse(open(path, encoding="utf-8").read(), path)
	for node in ast.walk(tree):
		if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
			for dt, names in ATTR_RECEIVERS.items():
				if dt != settings_doctype(path):
					continue
				if node.value.id in names and node.attr not in fields_of[dt] | META_KEYS | {"get", "meta", "flags", "save", "name"}:
					bad(f"{rel}:{node.lineno}: settings.{node.attr} is not a field of {dt}")

# ---------------------------------------------------------------- 3. controllers
def class_name(doctype: str) -> str:
	return re.sub(r"[^A-Za-z0-9]", "", doctype)


for name in doctypes:
	slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
	py = os.path.join(APP, "amy_time", "doctype", slug, f"{slug}.py")
	if not os.path.exists(py):
		bad(f"{name}: controller {os.path.relpath(py, ROOT)} missing")
		continue
	tree = ast.parse(open(py, encoding="utf-8").read(), py)
	classes = {c.name: c for c in tree.body if isinstance(c, ast.ClassDef)}
	if class_name(name) not in classes:
		bad(f"{name}: class {class_name(name)} not found in controller")
		continue
	methods = {m.name for m in classes[class_name(name)].body if isinstance(m, ast.FunctionDef)}
	js = os.path.join(os.path.dirname(py), f"{slug}.js")
	if os.path.exists(js):
		src = open(js, encoding="utf-8").read()
		for call in re.findall(r'frm\.call\(\s*"([a-z_]+)"', src):
			if call not in methods:
				bad(f"{name}: {slug}.js calls frm.call('{call}') but the controller has no such method")

# ---------------------------------------------------------------- 3b. v16-safe queries
AGG = re.compile(r'fields\s*=\s*\[[^\]]*"\s*(sum|max|min|avg|count)\s*\(', re.I)
for root, _d, files in os.walk(APP):
	for fn in files:
		if fn.endswith(".py") and "tests" not in root and "patches" not in root:
			text = open(os.path.join(root, fn), encoding="utf-8").read()
			if AGG.search(text):
				bad(f"{fn}: SQL aggregate inside get_all(fields=[...]) is rejected by Frappe v16; use frappe.db.sql")

# ---------------------------------------------------------------- 4. translations
tr_path = os.path.join(APP, "translations", "ar.csv")
with open(tr_path, encoding="utf-8", newline="") as fh:
	for i, row in enumerate(csv.reader(fh), 1):
		if len(row) != 2 or not row[0] or not row[1]:
			bad(f"ar.csv line {i}: malformed row {row!r}")

if problems:
	print("\n".join(f"PROBLEM: {p}" for p in problems))
	print(f"\n{len(problems)} problem(s)")
	sys.exit(1)
print(f"metadata OK: {len(doctypes)} doctypes, controllers and field usage consistent")
