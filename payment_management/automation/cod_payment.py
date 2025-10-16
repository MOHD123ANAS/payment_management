import frappe
from frappe.utils import flt, nowdate

@frappe.whitelist()
def create_payment_entry_for_cod(doc, method=None):
    try:
        settings = frappe.get_single("Payment Entry Settings")

        
        if doc.mode_of_payment == "COD" and doc.workflow_state == "Delivered" and settings.enable_auto_payment:

            paid_to_account = settings.cash_receivable_account
            if not paid_to_account:
                frappe.throw("Cash Receivable Account is not set in Payment Entry Settings")

            
            if frappe.db.exists("Payment Entry Reference", {"reference_name": doc.name}):
                frappe.log_error(f"Payment Entry already exists for {doc.name}", "COD Payment Debug")
                return

            
            outstanding_amount = frappe.db.get_value("Sales Invoice", doc.name, "outstanding_amount") or 0

            if outstanding_amount <= 0:
                frappe.log_error(f"Skipped {doc.name}: No outstanding amount ({outstanding_amount})", "COD Payment Debug")
                return

            
            pe = frappe.get_doc({
                "doctype": "Payment Entry",
                "payment_type": "Receive",
                "party_type": "Customer",
                "party": doc.customer,
                "paid_to": paid_to_account,
                "paid_amount": flt(outstanding_amount),
                "received_amount": flt(outstanding_amount),
                "mode_of_payment": "Cash",
                "posting_date": doc.posting_date or nowdate(),
                "references": [{
                    "reference_doctype": "Sales Invoice",
                    "reference_name": doc.name,
                    "allocated_amount": flt(outstanding_amount),
                }],
                "company": doc.company
            })

            pe.insert(ignore_permissions=True)
            pe.submit()

            frappe.log_error(f"✅ Payment Entry {pe.name} created and submitted for {doc.name}", "COD Payment Debug")

        else:
            frappe.log_error(
                f"Skipped {doc.name}: mode_of_payment={doc.mode_of_payment}, "
                f"workflow_state={doc.workflow_state}, enable_auto_payment={settings.enable_auto_payment}",
                "COD Payment Debug"
            )

    except Exception as e:
        frappe.log_error(f"❌ Error creating Payment Entry for {doc.name}: {str(e)}", "COD Payment Error")
        frappe.throw(f"Error creating Payment Entry: {str(e)}")
