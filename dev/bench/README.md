Manual checks that need a running bench (used to verify the HR screen on Frappe v15 and v16).

- `admin_api_http_test.py PORT HOST` — logs in as Administrator and exercises every `amy_time.admin_api` endpoint over HTTP.
- `ui_test.py PORT HOST OUTDIR` — drives `/amy-hr` in headless Chrome (playwright) and saves screenshots.

Both expect the site's Administrator password to be `admin`. Not run in CI.
