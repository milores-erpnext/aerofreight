frappe.ui.form.on("Purchase Invoice", {
    before_save(frm) {
        if (frm._invoice_type_selected) return;

        frappe.validated = false;

        const dialog = new frappe.ui.Dialog({
            title: "Select Invoice Type",
            fields: [
                {
                    fieldname: "invoice_type",
                    fieldtype: "Select",
                    label: "Invoice Type",
                    options: "Trade\nExpense",
                    reqd: 1
                }
            ],
            primary_action_label: "Continue",
            primary_action(values) {
                dialog.hide();

                let tags = (frm.doc._user_tags || "")
                    .split(",")
                    .map(t => t.trim())
                    .filter(Boolean);

                // Remove previous Trade / Expense tags
                tags = tags.filter(t => !["Trade", "Expense"].includes(t));

                // Add selected tag
                tags.push(values.invoice_type);

                frm.doc._user_tags = tags.join(",");

                frm._invoice_type_selected = true;

                frm.save().then(() => {
                    frm._invoice_type_selected = false;
                });
            }
        });

        dialog.show();
    }
});
