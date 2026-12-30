frappe.ui.form.on("Purchase Invoice", {

    refresh(frm) {
        const restricted_roles = [
            'Purchase Master Manager',
            'Purchase User',
            'Sales Master Manager',
            'Sales User',
            'Stock Manager',
            'Stock User'
        ];

        const is_administrator = frappe.session.user === 'Administrator';

        const has_all_roles = restricted_roles.every(
            role => frappe.user_roles.includes(role)
        );

        const should_hide = !is_administrator && has_all_roles;

        frm.fields_dict.items.grid.update_docfield_property(
            'valuation_rate',
            'hidden',
            should_hide
        );

        frm.refresh_field('items');
    },

    before_save(frm) {
        // Already chosen in this save cycle, or already tagged
        if (frm._invoice_type) return;

        const existing = (frm.doc._user_tags || "")
            .split(",").map(t => t.trim())
            .filter(t => ["Trade", "Expense"].includes(t));
        if (existing.length) return;

        frappe.validated = false;

        const dialog = new frappe.ui.Dialog({
            title: "Select Invoice Type",
            fields: [{
                fieldname: "invoice_type",
                fieldtype: "Select",
                label: "Invoice Type",
                options: "Trade\nExpense",
                reqd: 1
            }],
            primary_action_label: "Continue",
            primary_action(values) {
                dialog.hide();
                frm._invoice_type = values.invoice_type;
                frm.save();
            }
        });
        dialog.show();
    },

    after_save(frm) {
        if (!frm._invoice_type) return;

        const tag = frm._invoice_type;
        frm._invoice_type = null;

        // Remove any old Trade/Expense tag, then add the new one
        const old = (frm.doc._user_tags || "")
            .split(",").map(t => t.trim())
            .filter(t => ["Trade", "Expense"].includes(t) && t !== tag);

        const calls = old.map(t => frappe.xcall("frappe.desk.doctype.tag.tag.remove_tag", {
            tag: t, dt: frm.doctype, dn: frm.docname
        }));

        Promise.all(calls)
            .then(() => frappe.xcall("frappe.desk.doctype.tag.tag.add_tag", {
                tag: tag, dt: frm.doctype, dn: frm.docname
            }))
            .then(() => frm.reload_doc());
    }
});