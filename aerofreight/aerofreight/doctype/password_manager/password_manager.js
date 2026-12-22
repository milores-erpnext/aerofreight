// Copyright (c) 2026, Milores and contributors
// For license information, please see license.txt

frappe.ui.form.on("Password Manager", {
    refresh(frm) {
        show_employee_names(frm);
        frm.set_df_property("url", "read_only", !!frm.doc.url);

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
    },
    employees(frm) {
        show_employee_names(frm);
    }
});




async function show_employee_names(frm) {
    const control = frm.fields_dict.employees;
    if (!control) return;

    const rows = frm.doc.employees || [];
    const link_field = control.get_link_field().fieldname;

    const employee_names = {};

    await Promise.all(rows.map(async (row) => {
        const employee_id = row[link_field];

        if (!employee_id) return;

        const response = await frappe.db.get_value(
            "Employee",
            employee_id,
            "employee_name"
        );

        employee_names[employee_id] =
            response.message?.employee_name || employee_id;
    }));

    control.get_pill_html = function (value) {
        const label = employee_names[value] || value;
        const encoded_value = encodeURIComponent(value);

        return `
            <button type="button"
                class="data-pill btn tb-selected-value"
                data-value="${encoded_value}">
                <span class="btn-link-to-form">
                    ${frappe.utils.escape_html(label)}
                </span>
                <span class="btn-remove">
                    ${frappe.utils.icon("x")}
                </span>
            </button>
        `;
    };

    const values = rows.map(row => row[link_field]);
    control.set_pill_html(values);
}