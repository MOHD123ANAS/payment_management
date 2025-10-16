import frappe
from frappe.utils import nowdate

@frappe.whitelist(allow_guest=False)
def create_payment_entry(customer, amount, mode_of_payment, reference_no, posting_date=None):
    

    
    if not all([customer, amount, mode_of_payment, reference_no]):
        frappe.throw("Missing required parameter")

    company = frappe.defaults.get_defaults().get("company")
    if not company:
        frappe.throw("No default company set in your user defaults")

    
    mop_doc = frappe.get_doc("Mode of Payment", mode_of_payment)
    if not mop_doc.enabled:
        frappe.throw(f"Mode of Payment '{mode_of_payment}' is not enabled")

    if not mop_doc.accounts:
        frappe.throw(f"No account set in Mode of Payment: {mode_of_payment}")

    
    paid_to_account_row = next(
        (row for row in mop_doc.accounts if row.company == company),
        None
    )
    if not paid_to_account_row:
        frappe.throw(f"No account found in Mode of Payment '{mode_of_payment}' for company {company}")

    paid_to = paid_to_account_row.default_account
    paid_to_currency = frappe.get_value("Account", paid_to, "account_currency")

    
    paid_from = frappe.get_value("Company", company, "default_receivable_account")
    if not paid_from:
        frappe.throw(f"Default Receivable Account not set for company {company}")

    paid_from_currency = frappe.get_value("Account", paid_from, "account_currency")

    
    pe = frappe.get_doc({
        "doctype": "Payment Entry",
        "payment_type": "Receive",
        "party_type": "Customer",
        "party": customer,
        "posting_date": posting_date or nowdate(),
        "mode_of_payment": mode_of_payment,
        "paid_from": paid_from,
        "paid_from_account_currency": paid_from_currency,
        "paid_to": paid_to,
        "paid_to_account_currency": paid_to_currency,
        "paid_amount": float(amount),
        "received_amount": float(amount),
        "source_exchange_rate": 1,
        "target_exchange_rate": 1,
        "reference_no": reference_no,
        "reference_date": posting_date or nowdate(),
        "allocate_advances_automatically": 1,
        "flags": {"submit_after_insert": 1}
    })

    
    pe.insert(ignore_permissions=True)
    pe.submit()
    frappe.db.commit()

    
    return {
        "message": "Payment Entry created & submitted successfully",
        "payment_entry": pe.name,
        "customer": customer,
        "company": company,
        "paid_to": paid_to,
        "paid_from": paid_from
    }
