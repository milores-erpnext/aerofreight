// Copyright (c) 2026, Milores and contributors
// For license information, please see license.txt

frappe.ui.form.on("Password Manager", {
    refresh(frm) {
        if (frm.is_new()) return;

        frm.add_custom_button(__("Show Password"), () => {
            frappe.call({
                method: "aerofreight.aerofreight.doctype.password_manager.password_manager.get_password_value",
                args: { docname: frm.doc.name },
                callback(r) {
                    if (r.message) {
                        frappe.msgprint({
                            title: __("Password"),
                            message: `<code>${frappe.utils.escape_html(r.message)}</code>`,
                            indicator: "green",
                        });
                    }
                },
            });
        });

        // Only the creator can change who can see the password
        frm.set_df_property("show_password", "read_only", frm.doc.owner !== frappe.session.user);
        frm.set_df_property("employees", "read_only", frm.doc.owner !== frappe.session.user);
    },

    show_password(frm) {
        frm.toggle_reqd("employees", frm.doc.show_password === "Only to selected employees");
    },
    go(frm) {
        if (frm.doc.url) {
                window.open(frm.doc.url, "_blank");
        }
    }
});
