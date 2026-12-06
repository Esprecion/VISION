import frappe
from frappe import _
from frappe.utils import getdate, now_datetime, today

MODULE_DOCTYPES = {
	"business_dev": "Deal",
	"finance": "Invoice",
	"operations": "Project",
}

CLOSED_DEAL_STAGES = {"Closed", "Closed Lost", "Closed Won", "Lost", "Won"}

EXECUTIVE_ROLES = {"System Manager", "System Admin", "CBO", "COO", "CFO", "CTO"}

AR_AGING_BUCKETS = ("Current", "1-30", "31-60", "61-90", "90+")

DETAIL_FIELDS = {
	"Client": [
		"client_name",
		"first_name",
		"last_name",
		"street_barangay",
		"city_municipality",
		"province",
		"postal_code",
		"country",
		"territory",
		"contact_person",
		"contact_email",
		"contact_phone",
	],
	"Client Payment": ["invoice", "client", "amount", "payment_date", "payment_method", "reference"],
	"Deal": ["deal_title", "client", "territory", "stage", "value", "expected_close_date"],
	"Deployment": [
		"application_name",
		"project",
		"hosting_platform",
		"url",
		"status",
		"deployment_details",
		"last_deployed",
		"last_checked",
	],
	"Expense": ["category", "amount", "expense_date", "project"],
	"Invoice": [
		"client",
		"contract",
		"amount",
		"paid_amount",
		"outstanding_amount",
		"issue_date",
		"due_date",
		"status",
		"milestone",
	],
	"Pipeline Stage": ["stage_name", "sequence", "color", "is_locked"],
	"Product": ["product_name", "type", "description"],
	"Project": [
		"project_name",
		"contract",
		"client",
		"project_type",
		"description",
		"stage",
		"start_date",
		"committed_date",
		"actual_delivery_date",
	],
	"Service Contract": [
		"client",
		"deal",
		"value",
		"start_date",
		"end_date",
		"status",
		"payment_terms_days",
		"terms_and_conditions",
	],
}


def _require_module_read(module):
	doctype = MODULE_DOCTYPES[module]
	if not frappe.has_permission(doctype, "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def _require_doctype_read(doctype):
	if not frappe.has_permission(doctype, "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def _require_executive_read():
	roles = set(frappe.get_roles(frappe.session.user))
	if frappe.session.user != "Administrator" and not roles & EXECUTIVE_ROLES:
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def _date_filters(fieldname, from_date=None, to_date=None):
	filters = {}
	if from_date:
		filters[fieldname] = [">=", str(from_date)[:10]]
	if to_date:
		if from_date:
			filters[fieldname] = ["between", [str(from_date)[:10], str(to_date)[:10]]]
		else:
			filters[fieldname] = ["<=", str(to_date)[:10]]
	return filters


def _client_filters(client=None):
	return {"client": client} if client else {}


def _parse_as_of(value=None):
	if value in (None, ""):
		return getdate(today())
	try:
		return getdate(value)
	except Exception:
		frappe.throw(_("As of date is invalid"), frappe.ValidationError)


def _aging_bucket(days_overdue):
	if days_overdue <= 0:
		return "Current"
	if days_overdue <= 30:
		return "1-30"
	if days_overdue <= 60:
		return "31-60"
	if days_overdue <= 90:
		return "61-90"
	return "90+"


def _rows(doctype, fields, filters=None):
	return frappe.get_all(doctype, filters=filters or {}, fields=fields, limit_page_length=500)


def _record(doctype, row, title_field, subtitle_field=None, meta_field=None):
	return {
		"doctype": doctype,
		"name": row.name,
		"title": row.get(title_field) or row.name,
		"subtitle": row.get(subtitle_field) if subtitle_field else "",
		"meta": row.get(meta_field) if meta_field else "",
	}


def _client_subtitle(row):
	address = ", ".join(
		part
		for part in (
			row.get("street_barangay"),
			row.get("city_municipality"),
			row.get("province"),
		)
		if part
	)
	return address or row.get("territory") or row.get("address") or ""


def _count(values):
	counts = {}
	for value in values:
		key = value or "Unassigned"
		counts[key] = counts.get(key, 0) + 1
	return counts


def _number(value):
	return float(value or 0)


def _threshold(value, unit):
	if unit == "currency":
		return f"PHP {value:,.0f}"
	if unit == "percent":
		return f"{value:g}%"
	if unit == "days":
		return f"{value:g} days"
	return f"{value:g}"


def _metric(key, label, value, unit, green, amber, lower_is_better=False):
	value = _number(value)
	if lower_is_better:
		level = "green" if value <= green else "amber" if value <= amber else "red"
		rule = f"Green at most {_threshold(green, unit)}, " f"amber at most {_threshold(amber, unit)}"
	else:
		level = "green" if value >= green else "amber" if value >= amber else "red"
		rule = f"Green at least {_threshold(green, unit)}, " f"amber at least {_threshold(amber, unit)}"
	return {
		"key": key,
		"label": label,
		"value": value,
		"unit": unit,
		"level": level,
		"rule": rule,
	}


@frappe.whitelist()
def business_development_records_and_metrics(from_date=None, to_date=None, stage=None, client=None):
	_require_module_read("business_dev")

	deal_filters = _client_filters(client)
	deal_filters.update(_date_filters("expected_close_date", from_date, to_date))
	if stage:
		deal_filters["stage"] = stage
	deals = _rows(
		"Deal",
		["name", "deal_title", "client", "stage", "value", "expected_close_date"],
		deal_filters,
	)

	contract_filters = _client_filters(client)
	contract_filters.update(_date_filters("start_date", from_date, to_date))
	contracts = _rows(
		"Service Contract",
		["name", "client", "deal", "value", "start_date", "status"],
		contract_filters,
	)

	clients = _rows(
		"Client",
		[
			"name",
			"client_name",
			"first_name",
			"last_name",
			"street_barangay",
			"city_municipality",
			"province",
			"territory",
			"address",
		],
		{"name": client} if client else {},
	)
	products = _rows("Product", ["name", "product_name", "type"])

	contract_counts = _count(contract.status for contract in contracts)
	return {
		"metrics": {
			"deals_per_stage": _count(deal.stage for deal in deals),
			"open_deal_value": sum(
				_number(deal.value) for deal in deals if (deal.stage or "") not in CLOSED_DEAL_STAGES
			),
			"draft_contracts": contract_counts.get("Draft", 0),
			"finalized_contracts": contract_counts.get("Finalized", 0),
			"contract_counts": contract_counts,
		},
		"records": {
			"clients": [_record("Client", row, "client_name", _client_subtitle(row)) for row in clients],
			"products": [_record("Product", row, "product_name", "type") for row in products],
			"deals": [_record("Deal", row, "deal_title", "client", "stage") for row in deals],
			"contracts": [_record("Service Contract", row, "deal", "client", "status") for row in contracts],
		},
		"filters": {
			"from_date": str(from_date)[:10] if from_date else "",
			"to_date": str(to_date)[:10] if to_date else "",
			"stage": stage or "",
			"client": client or "",
		},
	}


@frappe.whitelist()
def operations_records_and_metrics(status=None, client=None):
	_require_module_read("operations")

	filters = _client_filters(client)
	if status:
		filters["stage"] = status
	projects = _rows(
		"Project",
		[
			"name",
			"project_name",
			"contract",
			"client",
			"project_type",
			"stage",
			"start_date",
			"committed_date",
		],
		filters,
	)

	return {
		"metrics": {
			"projects_per_status": _count(project.stage for project in projects),
			"projects_linked_to_contract": sum(1 for project in projects if project.contract),
		},
		"records": {
			"projects": [_record("Project", row, "project_name", "client", "stage") for row in projects]
		},
		"filters": {"status": status or "", "client": client or ""},
	}


@frappe.whitelist()
def finance_records_and_metrics(from_date=None, to_date=None, client=None):
	_require_module_read("finance")

	invoice_filters = _client_filters(client)
	invoice_filters.update(_date_filters("issue_date", from_date, to_date))
	invoices = _rows(
		"Invoice",
		[
			"name",
			"client",
			"amount",
			"paid_amount",
			"outstanding_amount",
			"issue_date",
			"due_date",
			"status",
		],
		invoice_filters,
	)

	payment_filters = _client_filters(client)
	payment_filters.update(_date_filters("payment_date", from_date, to_date))
	payments = []
	if frappe.has_permission("Client Payment", "read"):
		payments = _rows(
			"Client Payment",
			["name", "invoice", "client", "amount", "payment_date", "payment_method"],
			payment_filters,
		)

	expense_filters = _date_filters("expense_date", from_date, to_date)
	if client:
		project_names = frappe.get_all("Project", filters={"client": client}, pluck="name")
		expense_filters["project"] = ["in", project_names or ["__none__"]]
	expenses = _rows(
		"Expense",
		["name", "category", "amount", "expense_date", "project"],
		expense_filters,
	)

	payment_total = sum(_number(payment.amount) for payment in payments)
	invoice_paid_total = sum(_number(invoice.paid_amount) for invoice in invoices)
	return {
		"metrics": {
			"total_invoiced": sum(_number(invoice.amount) for invoice in invoices),
			"total_received": payment_total if payments else invoice_paid_total,
			"outstanding_balance": sum(_number(invoice.outstanding_amount) for invoice in invoices),
			"total_expenses": sum(_number(expense.amount) for expense in expenses),
		},
		"records": {
			"invoices": [_record("Invoice", row, "client", "issue_date", "status") for row in invoices],
			"payments": [
				_record("Client Payment", row, "invoice", "client", "payment_date") for row in payments
			],
			"expenses": [_record("Expense", row, "category", "project", "expense_date") for row in expenses],
		},
		"filters": {
			"from_date": str(from_date)[:10] if from_date else "",
			"to_date": str(to_date)[:10] if to_date else "",
			"client": client or "",
		},
	}


@frappe.whitelist()
def company_dashboard():
	_require_executive_read()

	deals = _rows("Deal", ["name", "client", "stage", "value"])
	contracts = _rows("Service Contract", ["name", "client", "status", "value", "start_date"])
	invoices = _rows(
		"Invoice",
		["name", "client", "amount", "paid_amount", "outstanding_amount", "status"],
	)
	payments = _rows("Client Payment", ["name", "invoice", "client", "amount", "payment_date"])
	expenses = _rows("Expense", ["name", "category", "amount", "expense_date"])
	projects = _rows(
		"Project",
		[
			"name",
			"client",
			"project_type",
			"stage",
			"start_date",
			"committed_date",
			"actual_delivery_date",
		],
	)
	deployments = _rows("Deployment", ["name", "status"])
	monthly_subs = frappe.get_all("Tool Subscription", filters={"billing_cycle": "Monthly"}, pluck="name")
	all_subs = frappe.get_all("Tool Subscription", pluck="name")
	cost_entries = frappe.get_all(
		"Tool Cost Entry",
		filters={"parent": ["in", monthly_subs or ["__none__"]]},
		fields=["month", "amount"],
		limit_page_length=0,
	)

	total_deals = len(deals)
	won_deals = sum(1 for deal in deals if deal.stage == "Won")
	open_deals = [deal for deal in deals if (deal.stage or "") not in CLOSED_DEAL_STAGES]
	open_deal_value = sum(_number(deal.value) for deal in open_deals)
	average_open_deal = open_deal_value / len(open_deals) if open_deals else 0
	finalized_contracts = sum(
		1 for contract in contracts if contract.status in ("Finalized", "Sent to Finance")
	)
	conversion_rate = (100 * won_deals / total_deals) if total_deals else 0

	payment_total = sum(_number(payment.amount) for payment in payments)
	invoice_paid_total = sum(_number(invoice.paid_amount) for invoice in invoices)
	revenue = payment_total if payments else invoice_paid_total
	expenses_total = sum(_number(expense.amount) for expense in expenses)
	net_burn = expenses_total - revenue
	outstanding = sum(_number(invoice.outstanding_amount) for invoice in invoices)
	revenue_clients = {
		invoice.client for invoice in invoices if invoice.client and _number(invoice.paid_amount) > 0
	}
	revenue_per_client = revenue / len(revenue_clients) if revenue_clients else 0

	delivered = [project for project in projects if project.actual_delivery_date]
	on_time = sum(
		1
		for project in delivered
		if project.committed_date and getdate(project.actual_delivery_date) <= getdate(project.committed_date)
	)
	on_time_rate = (100 * on_time / len(delivered)) if delivered else 0
	cycle_projects = [project for project in delivered if project.start_date and project.actual_delivery_date]
	average_cycle = (
		sum(
			(getdate(project.actual_delivery_date) - getdate(project.start_date)).days
			for project in cycle_projects
		)
		/ len(cycle_projects)
		if cycle_projects
		else 0
	)
	active_clients = len(
		{project.client for project in projects if project.stage != "Deployed" and project.client}
	)

	contract_starts = {}
	for contract in contracts:
		if contract.client and contract.start_date and getdate(contract.start_date) <= getdate(today()):
			current = contract_starts.get(contract.client)
			if current is None or getdate(contract.start_date) < getdate(current):
				contract_starts[contract.client] = contract.start_date
	tenure_days = [(getdate(today()) - getdate(start_date)).days for start_date in contract_starts.values()]
	average_tenure = sum(tenure_days) / len(tenure_days) if tenure_days else 0

	latest_month = max((entry.month for entry in cost_entries), default=None)
	latest_tool_cost = sum(_number(entry.amount) for entry in cost_entries if entry.month == latest_month)

	deployed_projects = sum(1 for project in projects if project.stage == "Deployed")
	testing_projects = sum(1 for project in projects if project.stage == "Testing")
	live_deployments = sum(1 for deployment in deployments if deployment.status == "Live")

	departments = [
		{
			"key": "business_development",
			"label": "Business Development",
			"route": "/business-dev/overview",
			"metrics": [
				_metric(
					"pipeline_conversion_rate",
					"Pipeline Conversion Rate",
					conversion_rate,
					"percent",
					25,
					10,
				),
				_metric(
					"open_deal_value",
					"Open Deal Value",
					open_deal_value,
					"currency",
					500000,
					100000,
				),
				_metric(
					"average_open_deal_value",
					"Average Open Deal Value",
					average_open_deal,
					"currency",
					100000,
					50000,
				),
				_metric(
					"finalized_contracts",
					"Finalized Contracts",
					finalized_contracts,
					"count",
					5,
					1,
				),
				_metric(
					"active_pipeline_deals",
					"Active Pipeline Deals",
					len(open_deals),
					"count",
					5,
					1,
				),
			],
		},
		{
			"key": "finance",
			"label": "Finance",
			"route": "/finance/overview",
			"metrics": [
				_metric("total_revenue", "Total Revenue", revenue, "currency", 250000, 100000),
				_metric(
					"net_burn_rate",
					"Net Burn Rate",
					net_burn,
					"currency",
					0,
					50000,
					lower_is_better=True,
				),
				_metric(
					"outstanding_receivables",
					"Outstanding Receivables",
					outstanding,
					"currency",
					0,
					100000,
					lower_is_better=True,
				),
				_metric(
					"revenue_per_client",
					"Revenue per Client",
					revenue_per_client,
					"currency",
					100000,
					50000,
				),
				_metric(
					"total_expenses",
					"Total Expenses",
					expenses_total,
					"currency",
					50000,
					100000,
					lower_is_better=True,
				),
			],
		},
		{
			"key": "operations",
			"label": "Operations",
			"route": "/operations/overview",
			"metrics": [
				_metric(
					"on_time_delivery_rate",
					"On-time Delivery Rate",
					on_time_rate,
					"percent",
					90,
					70,
				),
				_metric(
					"average_project_cycle_time",
					"Average Project Cycle Time",
					average_cycle,
					"days",
					30,
					60,
					lower_is_better=True,
				),
				_metric(
					"active_client_count",
					"Active Client Count",
					active_clients,
					"count",
					5,
					1,
				),
				_metric(
					"average_client_tenure",
					"Average Client Tenure",
					average_tenure,
					"days",
					365,
					180,
				),
				_metric(
					"tool_api_cost_trend",
					"Latest Monthly Tool Cost",
					latest_tool_cost,
					"currency",
					50000,
					100000,
					lower_is_better=True,
				),
			],
		},
		{
			"key": "technology",
			"label": "Technology",
			"route": "/operations/deployments",
			"metrics": [
				_metric(
					"live_deployments",
					"Live Deployments",
					live_deployments,
					"count",
					5,
					1,
				),
				_metric(
					"deployed_projects",
					"Deployed Projects",
					deployed_projects,
					"count",
					5,
					1,
				),
				_metric(
					"projects_in_testing",
					"Projects in Testing",
					testing_projects,
					"count",
					1,
					0,
				),
				_metric(
					"tracked_tools",
					"Tracked Tools",
					len(all_subs),
					"count",
					3,
					1,
				),
			],
		},
	]

	return {
		"last_updated": now_datetime().isoformat(),
		"departments": departments,
	}


@frappe.whitelist()
def get_accounts_receivable(as_of=None):
	_require_module_read("finance")
	as_of_date = _parse_as_of(as_of)

	invoices = frappe.get_all(
		"Invoice",
		fields=[
			"name",
			"client",
			"amount",
			"issue_date",
			"due_date",
			"status",
		],
		limit_page_length=0,
		ignore_permissions=True,
	)
	eligible_names = [
		row.name for row in invoices if not row.issue_date or getdate(row.issue_date) <= as_of_date
	]
	payments_by_invoice = {}
	if eligible_names:
		payments = frappe.get_all(
			"Client Payment",
			filters={
				"invoice": ["in", eligible_names],
				"payment_date": ["<=", str(as_of_date)],
			},
			fields=["invoice", "amount"],
			limit_page_length=0,
			ignore_permissions=True,
		)
		for payment in payments:
			payments_by_invoice[payment.invoice] = payments_by_invoice.get(payment.invoice, 0) + _number(
				payment.amount
			)

	rows = []
	bucket_totals = {bucket: 0 for bucket in AR_AGING_BUCKETS}
	for invoice in invoices:
		if invoice.issue_date and getdate(invoice.issue_date) > as_of_date:
			continue
		outstanding = max(_number(invoice.amount) - payments_by_invoice.get(invoice.name, 0), 0)
		if outstanding <= 0:
			continue
		due_date = getdate(invoice.due_date) if invoice.due_date else as_of_date
		days_overdue = (as_of_date - due_date).days
		bucket = _aging_bucket(days_overdue)
		bucket_totals[bucket] += outstanding
		rows.append(
			{
				"invoice": invoice.name,
				"client": invoice.client,
				"amount": outstanding,
				"issue_date": invoice.issue_date,
				"due_date": invoice.due_date,
				"days_overdue": days_overdue,
				"bucket": bucket,
				"status": invoice.status,
			}
		)

	rows.sort(key=lambda row: row["days_overdue"], reverse=True)
	return {
		"as_of": str(as_of_date),
		"rows": rows,
		"buckets": [{"bucket": bucket, "total": bucket_totals[bucket]} for bucket in AR_AGING_BUCKETS],
		"total_outstanding": sum(row["amount"] for row in rows),
	}


def _version_changes(data):
	try:
		parsed = frappe.parse_json(data) if data else {}
	except Exception:
		return []
	if not isinstance(parsed, dict):
		return []

	changes = []
	for change in parsed.get("changed") or []:
		if isinstance(change, list | tuple) and len(change) >= 3:
			changes.append({"field": change[0], "old": change[1], "new": change[2]})

	for row in parsed.get("row_changed") or []:
		if not isinstance(row, list | tuple) or not row:
			continue
		field_diffs = row[-1]
		if not isinstance(field_diffs, list | tuple):
			continue
		for diff in field_diffs:
			if isinstance(diff, list | tuple) and len(diff) >= 3:
				changes.append({"field": diff[0], "old": diff[1], "new": diff[2]})

	return changes


def _version_field_label(doctype, fieldname):
	meta = frappe.get_meta(doctype)
	field = meta.get_field(fieldname)
	if field:
		return field.label or fieldname

	for parent_field in meta.fields:
		if parent_field.fieldtype != "Table" or not parent_field.options:
			continue
		child_field = frappe.get_meta(parent_field.options).get_field(fieldname)
		if child_field:
			parent_label = parent_field.label or parent_field.fieldname
			return f"{parent_label} · {child_field.label or fieldname}"

	return str(fieldname or "").replace("_", " ").title()


def _version_value(value):
	if value is None or value == "":
		return "(empty)"
	if isinstance(value, list | dict):
		return frappe.as_json(value)
	return str(value)


@frappe.whitelist()
def get_record_history(doctype=None, name=None):
	if doctype not in DETAIL_FIELDS:
		frappe.throw(_("Unsupported record type."))
	_require_doctype_read(doctype)
	if not name or not frappe.db.exists(doctype, name):
		frappe.throw(_("Record not found."))

	metadata = (
		frappe.db.get_value(
			doctype,
			name,
			["creation", "modified", "modified_by", "owner"],
			as_dict=True,
		)
		or {}
	)

	versions = frappe.get_all(
		"Version",
		filters={"ref_doctype": doctype, "docname": name},
		fields=["name", "data", "owner", "creation"],
		order_by="creation desc",
		limit_page_length=100,
		ignore_permissions=True,
	)

	history = []
	for version in versions:
		changes = []
		for change in _version_changes(version.data):
			changes.append(
				{
					"field": change["field"],
					"label": _version_field_label(doctype, change["field"]),
					"old": _version_value(change["old"]),
					"new": _version_value(change["new"]),
				}
			)
		if changes:
			history.append(
				{
					"name": version.name,
					"owner": version.owner,
					"creation": version.creation,
					"changes": changes,
				}
			)

	return {
		"doctype": doctype,
		"name": name,
		"metadata": metadata,
		"history": history,
	}


@frappe.whitelist()
def get_dashboard_record(doctype=None, name=None):
	if doctype not in DETAIL_FIELDS:
		frappe.throw(_("Unsupported record type."))
	_require_doctype_read(doctype)
	if not name or not frappe.db.exists(doctype, name):
		frappe.throw(_("Record not found."))

	doc = frappe.get_doc(doctype, name)
	fields = []
	for fieldname in DETAIL_FIELDS[doctype]:
		value = doc.get(fieldname)
		if value in (None, ""):
			continue
		meta = doc.meta.get_field(fieldname)
		fields.append(
			{
				"label": meta.label if meta else fieldname,
				"value": value,
				"fieldtype": meta.fieldtype if meta else "Data",
			}
		)
	return {"doctype": doctype, "name": name, "fields": fields}


@frappe.whitelist()
def log_dashboard_error(source=None, message=None):
	frappe.log_error(
		message=str(message or "Unknown dashboard error")[:2000],
		title=f"Dashboard error: {source or 'unknown'}",
	)
	return {"ok": True}
