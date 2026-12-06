import frappe
from frappe.exceptions import ValidationError
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt

from my_custom_app.business_development.doctype.service_contract.service_contract import (
	finalize_contract,
)
from my_custom_app.tests.cleanup import delete_created


class TestUseCaseGaps(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.created = []
		self.suffix = frappe.generate_hash(length=8)
		self.stage = self._insert(
			frappe.get_doc(
				{
					"doctype": "Pipeline Stage",
					"stage_name": f"Gap Stage {self.suffix}",
				}
			)
		)
		self.client = self._insert(
			frappe.get_doc(
				{
					"doctype": "Client",
					"client_name": f"Gap Client {self.suffix}",
				}
			)
		)
		self.product = self._insert(
			frappe.get_doc(
				{
					"doctype": "Product",
					"product_name": f"Gap Product {self.suffix}",
					"type": "Software",
					"price": 1200.5,
				}
			)
		)
		self.deal = self._insert(
			frappe.get_doc(
				{
					"doctype": "Deal",
					"deal_title": f"Gap Deal {self.suffix}",
					"client": self.client.name,
					"stage": self.stage.name,
					"items": [
						{
							"product": self.product.name,
							"quantity": 1,
							"price": 100000,
						}
					],
				}
			)
		)
		self.contract = self._insert(
			frappe.get_doc(
				{
					"doctype": "Service Contract",
					"client": self.client.name,
					"deal": self.deal.name,
					"contract_title": f"Gap Contract {self.suffix}",
					"scope": "Software rollout and support.",
					"start_date": "2026-01-01",
					"end_date": "2026-12-31",
					"payment_milestones": [
						{
							"milestone_name": "Full Payment",
							"payment_condition": "On signing",
							"payment_percent": 100,
							"amount": 100000,
						}
					],
				}
			)
		)

	def tearDown(self):
		frappe.set_user("Administrator")
		delete_created(self.created)

	def _insert(self, doc):
		doc.insert(ignore_permissions=True)
		self.created.append((doc.doctype, doc.name))
		return doc

	def _assert_delete_blocked(self, doctype, name, expected):
		with self.assertRaises(ValidationError) as ctx:
			frappe.delete_doc(doctype, name, force=True, ignore_permissions=True)
		self.assertIn(expected, str(ctx.exception).lower())

	def _project(self, label="linked"):
		return self._insert(
			frappe.get_doc(
				{
					"doctype": "Project",
					"project_name": f"{label.title()} Project {self.suffix}",
					"client": self.client.name,
					"stage": "Deployed",
					"committed_date": "2026-12-01",
				}
			)
		)

	def _deployment(self, project):
		return self._insert(
			frappe.get_doc(
				{
					"doctype": "Deployment",
					"application_name": f"Gap Deployment {self.suffix}",
					"project": project.name,
					"hosting_platform": "Vercel",
					"url": "https://gap.example.com",
					"status": "Live",
					"last_deployed": "2026-02-01 10:00:00",
					"last_checked": "2026-02-01 11:00:00",
				}
			)
		)

	def test_uc07_client_delete_blocked_with_linked_deals_and_contracts(self):
		self._assert_delete_blocked("Client", self.client.name, "linked deals or contracts")

	def test_uc08_product_delete_blocked_with_linked_deals(self):
		self._assert_delete_blocked("Product", self.product.name, "linked deals")

	def test_uc08_product_price_is_saved(self):
		self.assertEqual(flt(frappe.db.get_value("Product", self.product.name, "price"), 2), 1200.5)

	def test_uc09_deal_delete_blocked_with_linked_contracts(self):
		self._assert_delete_blocked("Deal", self.deal.name, "linked contracts")

	def test_uc09_deal_delete_removes_stage_logs(self):
		deal = self._insert(
			frappe.get_doc(
				{
					"doctype": "Deal",
					"deal_title": f"Unlinked Deal {self.suffix}",
					"client": self.client.name,
					"stage": self.stage.name,
				}
			)
		)
		self.assertTrue(frappe.db.exists("Stage Log", {"deal": deal.name}))

		frappe.delete_doc("Deal", deal.name, force=True, ignore_permissions=True)

		self.assertFalse(frappe.db.exists("Deal", deal.name))
		self.assertFalse(frappe.db.exists("Stage Log", {"deal": deal.name}))

	def test_uc10_stage_delete_blocked_with_linked_deals(self):
		self._assert_delete_blocked("Pipeline Stage", self.stage.name, "linked deals")

	def test_uc11_contract_title_and_scope_are_saved(self):
		self.assertEqual(self.contract.contract_title, f"Gap Contract {self.suffix}")
		self.assertEqual(self.contract.scope, "Software rollout and support.")

	def test_uc14_contract_cannot_skip_to_sent_to_finance(self):
		self.contract.status = "Sent to Finance"
		with self.assertRaises(ValidationError) as ctx:
			self.contract.save(ignore_permissions=True)
		self.assertIn("after finalization", str(ctx.exception).lower())

	def test_uc14_contract_cannot_be_finalized_without_action(self):
		self.contract.status = "Finalized"
		with self.assertRaises(ValidationError) as ctx:
			self.contract.save(ignore_permissions=True)
		self.assertIn("use finalize contract", str(ctx.exception).lower())

	def test_uc18_finalized_contract_generates_named_project(self):
		finalize_contract(self.contract.name)
		project_name = frappe.db.get_value("Project", {"contract": self.contract.name}, "name")
		self.assertTrue(project_name)
		project = frappe.get_doc("Project", project_name)
		self.created.append(("Project", project.name))
		self.assertEqual(project.project_name, f"Gap Contract {self.suffix}")
		self.assertEqual(project.description, "Software rollout and support.")
		self.assertEqual(project.client, self.client.name)
		self.assertEqual(project.stage, "Not started")

	def test_uc19_independent_project_can_be_created(self):
		project = self._insert(
			frappe.get_doc(
				{
					"doctype": "Project",
					"project_name": f"Independent Project {self.suffix}",
					"client": self.client.name,
					"stage": "Not started",
					"committed_date": "2026-12-01",
				}
			)
		)
		self.assertFalse(project.contract)
		self.assertEqual(project.client, self.client.name)

	def test_uc19_project_delete_blocked_with_linked_deployments(self):
		project = self._project()
		self._deployment(project)

		self._assert_delete_blocked(
			"Project",
			project.name,
			"this project cannot be deleted while it has linked deployed applications.",
		)
		self.assertTrue(frappe.db.exists("Project", project.name))

	def test_uc19_project_delete_allowed_after_deployments_are_unlinked(self):
		project = self._project()
		deployment = self._deployment(project)

		frappe.delete_doc("Deployment", deployment.name, force=True, ignore_permissions=True)
		frappe.delete_doc("Project", project.name, force=True, ignore_permissions=True)
		self.assertFalse(frappe.db.exists("Project", project.name))

	def _invoice(self, amount=75000):
		return self._insert(
			frappe.get_doc(
				{
					"doctype": "Invoice",
					"client": self.client.name,
					"amount": amount,
					"issue_date": "2026-01-20",
					"due_date": "2026-02-19",
					"status": "Sent",
				}
			)
		)

	def _payment(self, invoice, amount, payment_date="2026-01-25"):
		return frappe.get_doc(
			{
				"doctype": "Client Payment",
				"invoice": invoice.name,
				"amount": amount,
				"payment_date": payment_date,
				"payment_method": "Bank Transfer",
			}
		)

	def test_uc20_new_invoice_has_full_outstanding_amount(self):
		invoice = self._invoice(75000)
		values = frappe.db.get_value(
			"Invoice",
			invoice.name,
			["paid_amount", "outstanding_amount"],
			as_dict=True,
		)
		self.assertEqual(flt(values.paid_amount, 2), 0)
		self.assertEqual(flt(values.outstanding_amount, 2), 75000)

	def test_uc22_payment_rejects_negative_amount(self):
		invoice = self._invoice()
		with self.assertRaises(ValidationError) as ctx:
			self._payment(invoice, -100).insert(ignore_permissions=True)
		self.assertIn("greater than zero", str(ctx.exception).lower())

	def test_uc22_payment_rejects_zero_amount(self):
		invoice = self._invoice()
		with self.assertRaises(ValidationError) as ctx:
			self._payment(invoice, 0).insert(ignore_permissions=True)
		self.assertIn("complete all required payment details", str(ctx.exception).lower())

	def test_uc22_payment_rejects_future_date(self):
		invoice = self._invoice()
		with self.assertRaises(ValidationError) as ctx:
			self._payment(invoice, 100, payment_date="2999-01-01").insert(ignore_permissions=True)
		self.assertIn("future", str(ctx.exception).lower())
