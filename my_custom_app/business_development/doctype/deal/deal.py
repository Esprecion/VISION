import frappe
from frappe import _
from frappe.model.document import Document


class Deal(Document):
	def on_trash(self):
		if frappe.db.exists("Service Contract", {"deal": self.name}):
			frappe.throw(
				_("This deal cannot be deleted while it has linked contracts."),
				frappe.ValidationError,
			)
		frappe.db.delete("Stage Log", {"deal": self.name})

	def validate(self):
		for item in self.items:
			item.amount = (item.quantity or 0) * (item.price or 0)
		self.value = sum((item.amount or 0) for item in self.items)

	def on_update(self):
		previous = self.get_doc_before_save()

		if not previous:
			frappe.get_doc(
				{
					"doctype": "Stage Log",
					"deal": self.name,
					"from_stage": None,
					"to_stage": self.stage,
					"changed_on": frappe.utils.now(),
				}
			).insert(ignore_permissions=True)
			return

		if previous.stage != self.stage:
			frappe.get_doc(
				{
					"doctype": "Stage Log",
					"deal": self.name,
					"from_stage": previous.stage,
					"to_stage": self.stage,
					"changed_on": frappe.utils.now(),
				}
			).insert(ignore_permissions=True)
