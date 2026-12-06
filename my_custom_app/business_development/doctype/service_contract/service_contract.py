import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, now_datetime

from my_custom_app.finance.projects import ensure_project

FINALIZED_STATUSES = {"Finalized", "Sent to Finance"}
FINALIZE_ALLOWED_FROM = {"Draft"}
DRAFT_LIKE_STATUSES = {"Draft", "Under Negotiation"}
PERCENT_TOLERANCE = 0.01


class ServiceContract(Document):
	def validate(self):
		self._enforce_finalized_edit_guard()
		self._enforce_status_transition_guard()
		self._sync_contract_value()
		self._validate_milestones()

	def before_save(self):
		self._record_finalized_edit_audit()

	def on_update(self):
		# Projects are created only by finalize_contract.
		return

	def _is_finalized_contract(self):
		status = self.status or self.get_db_value("status")
		return status in FINALIZED_STATUSES

	def _enforce_status_transition_guard(self):
		previous = self.get_doc_before_save()
		if not previous:
			if self.status == "Sent to Finance":
				frappe.throw(_("Contracts can only move to Sent to Finance after finalization."))
			if self.status == "Finalized" and not self.flags.allow_finalize_transition:
				frappe.throw(_("Use Finalize Contract to finalize a draft contract."))
			return

		if previous.status == self.status:
			return

		if self.status == "Sent to Finance" and previous.status != "Finalized":
			frappe.throw(_("Contracts can only move to Sent to Finance after finalization."))

		if self.status == "Finalized" and not self.flags.allow_finalize_transition:
			frappe.throw(_("Use Finalize Contract to finalize a draft contract."))

		if previous.status == "Finalized" and self.status != "Sent to Finance":
			frappe.throw(_("Finalized contracts can only move to Sent to Finance."))

		if previous.status == "Sent to Finance" and self.status != "Sent to Finance":
			frappe.throw(_("Sent to Finance contracts cannot change status."))

	def _enforce_finalized_edit_guard(self):
		previous = self.get_doc_before_save()
		if not previous or previous.status not in FINALIZED_STATUSES:
			return
		if self.flags.allow_finalized_edit:
			return

		allowed = {"payment_milestones", "payment_terms_days", "terms_and_conditions"}
		changed = []
		for df in self.meta.fields:
			if df.fieldtype in ("Section Break", "Column Break", "Tab Break", "HTML", "Button"):
				continue
			if df.fieldname in allowed:
				continue
			if self.has_value_changed(df.fieldname):
				changed.append(df.fieldname)
		if changed:
			frappe.throw(
				_("Finalized contracts can only change milestones or payment terms. Changed: {0}").format(
					", ".join(changed)
				)
			)

	def _deal_value(self):
		if not self.deal:
			return 0
		value = frappe.db.get_value("Deal", self.deal, "value")
		return flt(value)

	def _sync_contract_value(self):
		if self.flags.skip_milestone_sync:
			self.value = flt(sum(flt(m.amount) for m in self.payment_milestones), 2)
			return

		previous = self.get_doc_before_save()
		use_deal_value = not previous or previous.status in DRAFT_LIKE_STATUSES
		deal_value = self._deal_value() if use_deal_value else 0
		sum_amounts = flt(sum(flt(m.amount) for m in self.payment_milestones), 2)
		self.value = flt(deal_value, 2) if deal_value > 0 else sum_amounts

		for m in self.payment_milestones:
			percent = flt(m.payment_percent, 6)
			if deal_value > 0:
				m.amount = flt(deal_value * percent / 100, 2)
			else:
				m.amount = flt(m.amount, 2)
				if sum_amounts > 0 and not percent:
					m.payment_percent = flt(flt(m.amount) / sum_amounts * 100, 6)
		if deal_value > 0:
			self.value = flt(sum(flt(m.amount) for m in self.payment_milestones), 2)

	def _validate_milestones(self):
		if self.flags.skip_milestone_validation:
			return
		if not self.payment_milestones:
			return

		seen = set()
		for idx, m in enumerate(self.payment_milestones, start=1):
			name = (m.milestone_name or "").strip()
			condition = (m.payment_condition or "").strip()
			if not name:
				frappe.throw(_("Row {0}: Milestone name is required.").format(idx))
			if not condition:
				frappe.throw(_("Row {0}: Payment condition is required.").format(idx))
			key = name.lower()
			if key in seen:
				frappe.throw(_("Row {0}: Duplicate milestone name {1}.").format(idx, frappe.bold(name)))
			seen.add(key)
			if flt(m.payment_percent, 6) <= 0:
				frappe.throw(_("Row {0}: Payment percent must be greater than 0.").format(idx))

		total_percent = flt(sum(flt(m.payment_percent, 6) for m in self.payment_milestones), 6)
		if abs(total_percent - 100) > PERCENT_TOLERANCE:
			frappe.throw(_("Payment split must total 100%."))

	def _completeness_errors(self):
		errors = []
		if not (self.contract_title or "").strip():
			errors.append(_("Contract Title is required."))
		if not self.client:
			errors.append(_("Client is required."))
		if not self.deal:
			errors.append(_("Deal is required."))
		if not self.start_date:
			errors.append(_("Start Date is required."))
		if not self.end_date:
			errors.append(_("End Date is required."))
		if not self.payment_milestones:
			errors.append(_("At least one payment milestone is required."))
		for idx, m in enumerate(self.payment_milestones, start=1):
			if not (m.milestone_name or "").strip():
				errors.append(_("Row {0}: Milestone name is required.").format(idx))
			if not (m.payment_condition or "").strip():
				errors.append(_("Row {0}: Payment condition is required.").format(idx))
			if flt(m.payment_percent, 6) <= 0:
				errors.append(_("Row {0}: Payment percent must be greater than 0.").format(idx))
		total_percent = flt(sum(flt(m.payment_percent, 6) for m in self.payment_milestones), 6)
		if self.payment_milestones and abs(total_percent - 100) > PERCENT_TOLERANCE:
			errors.append(_("Payment split must total 100%."))
		return errors

	def _record_finalized_edit_audit(self):
		previous = self.get_doc_before_save()
		if not previous or not self.flags.allow_finalized_edit:
			return
		if previous.status not in FINALIZED_STATUSES or self.status not in FINALIZED_STATUSES:
			return

		changes = []
		for field in ("payment_terms_days", "terms_and_conditions"):
			old = previous.get(field)
			new = self.get(field)
			if old != new:
				changes.append(f"{field}: {old!r} -> {new!r}")

		old_rows = {row.name: row for row in previous.payment_milestones}
		new_rows = {row.name: row for row in self.payment_milestones if row.name}
		for name, old in old_rows.items():
			new = new_rows.get(name)
			if not new:
				changes.append(f"milestone removed: {old.milestone_name!r}")
				continue
			for f in ("milestone_name", "payment_condition", "payment_percent", "amount", "is_paid"):
				if (
					flt(old.get(f), 6) != flt(new.get(f), 6)
					if isinstance(old.get(f), int | float) or isinstance(new.get(f), int | float)
					else old.get(f) != new.get(f)
				):
					changes.append(f"{old.milestone_name or name}.{f}: {old.get(f)!r} -> {new.get(f)!r}")
		for row in self.payment_milestones:
			if row.name and row.name in old_rows:
				continue
			changes.append(
				f"milestone added: {row.milestone_name!r} ({row.payment_percent!r}%, {row.amount!r})"
			)

		if changes:
			self.flags.finalized_edit_audit_changes = changes


@frappe.whitelist()
def finalize_contract(name):
	doc = frappe.get_doc("Service Contract", name)
	doc.check_permission("write")
	if doc.status not in FINALIZE_ALLOWED_FROM:
		frappe.throw(_("Only Draft contracts can be finalized."))

	errors = doc._completeness_errors()
	if errors:
		frappe.throw(_("Cannot finalize contract:<br>{0}").format("<br>".join(errors)))

	savepoint = f"finalize_contract_{frappe.generate_hash(length=8)}"
	frappe.db.savepoint(savepoint)
	try:
		doc.status = "Finalized"
		doc.finalized_on = now_datetime()
		doc.flags.allow_finalize_transition = True
		doc.flags.allow_finalized_edit = True
		doc.save()
		ensure_project(doc)
	except Exception:
		frappe.log_error(
			title="Contract finalization failed",
			message=frappe.get_traceback(),
		)
		frappe.db.rollback(save_point=savepoint)
		frappe.throw(_("Finalization Failed — Please Retry."))

	return {"ok": True, "name": doc.name, "status": doc.status, "finalized_on": doc.finalized_on}


@frappe.whitelist()
def edit_finalized_contract(
	name, payment_milestones=None, payment_terms_days=None, terms_and_conditions=None
):
	doc = frappe.get_doc("Service Contract", name)
	doc.check_permission("write")
	if doc.status not in FINALIZED_STATUSES:
		frappe.throw(_("Only finalized contracts can be edited with this action."))

	if isinstance(payment_milestones, str):
		payment_milestones = frappe.parse_json(payment_milestones)
	if payment_milestones is None:
		payment_milestones = [m.as_dict() for m in doc.payment_milestones]

	doc.flags.allow_finalized_edit = True
	doc.set("payment_milestones", [])
	for row in payment_milestones:
		doc.append(
			"payment_milestones",
			{
				"milestone_name": row.get("milestone_name"),
				"payment_condition": row.get("payment_condition"),
				"payment_percent": row.get("payment_percent"),
				"amount": row.get("amount"),
				"is_paid": row.get("is_paid") or 0,
			},
		)
	if payment_terms_days is not None:
		doc.payment_terms_days = payment_terms_days
	if terms_and_conditions is not None:
		doc.terms_and_conditions = terms_and_conditions

	doc.save()
	changes = doc.flags.get("finalized_edit_audit_changes") or []
	if changes:
		frappe.get_doc(
			{
				"doctype": "Comment",
				"comment_type": "Info",
				"reference_doctype": "Service Contract",
				"reference_name": doc.name,
				"content": _("Finalized contract edited by {0} at {1}:<br>{2}").format(
					frappe.session.user,
					now_datetime(),
					"<br>".join(frappe.utils.escape_html(c) for c in changes),
				),
			}
		).insert(ignore_permissions=True)
	return {"ok": True, "name": doc.name, "status": doc.status}
