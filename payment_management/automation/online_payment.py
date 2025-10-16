import frappe

def set_auto_allocate_advances(doc, method):
    
    try:
        
        so_list = [d.sales_order for d in doc.items if d.sales_order]
        if not so_list:
            return          
        so_list = list(set(so_list))

        for so_name in so_list:
            mode = frappe.db.get_value("Sales Order", so_name, "mode_of_payment")
            if mode and mode.strip().upper() != "COD":
                doc.allocate_advances_automatically = 1
                frappe.logger().info(f"Auto-allocated advances for SI {doc.name} (SO: {so_name}, Mode: {mode})")
                break  
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Auto Allocate Advances Hook Error")
