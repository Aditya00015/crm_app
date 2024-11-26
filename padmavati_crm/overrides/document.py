from frappe.model.document import Document
import frappe

from frappe.utils import  cstr

def check_if_latest(self):

		self.load_doc_before_save(raise_exception=True)

		self._action = "save"
		previous = self._doc_before_save

		# previous is None for new document insert
		if not previous:
			self.check_docstatus_transition(0)
			return

		if cstr(previous.modified) != cstr(self._original_modified):
			pass
			

		if not self.meta.issingle:
			self.check_docstatus_transition(previous.docstatus)

