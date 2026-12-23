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

        const can_edit = frappe.session.user === "Administrator" ||
                        frm.doc.owner === frappe.session.user;

        frm.set_df_property("show_password", "read_only", !can_edit);
        frm.set_df_property("employees", "read_only", !can_edit);

    },

    show_password(frm) {
        if (frm.doc.show_password !== "Only to selected employees") {
            frm.clear_table("employees");
            frm.refresh_field("employees");
        }

        frm.toggle_reqd(
            "employees",
            frm.doc.show_password === "Only to selected employees"
        );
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

    const link_field = control.get_link_field().fieldname;
    const get_values = () => (frm.doc.employees || []).map(row => row[link_field]);
    const employee_names = control.employee_names || (control.employee_names = {});

    const is_read_only =
        control.df.read_only ||
        (!frm.is_new() && frm.doc.owner !== frappe.session.user);

    // Set this up first, so it also works on new and empty entries
    control.get_pill_html = function (value) {
        if (!(value in employee_names)) {
            employee_names[value] = value; // show the ID while loading

            frappe.xcall(
                "aerofreight.aerofreight.doctype.password_manager.password_manager.get_employee_name",
                { employee: value }
            ).then(name => {
                employee_names[value] = name || value;
                control.set_pill_html(get_values());
            });
        }

        return `
            <button type="button"
                class="data-pill btn tb-selected-value"
                data-value="${encodeURIComponent(value)}">
                <span class="btn-link-to-form">
                    ${frappe.utils.escape_html(employee_names[value])}
                </span>
                <span class="btn-remove">
                    ${frappe.utils.icon("x")}
                </span>
            </button>
        `;
    };

    if (!get_values().length) return;

    // Names of the already saved employees
    if (!frm.is_new()) {
        try {
            const response = await frappe.call({
                method: "aerofreight.aerofreight.doctype.password_manager.password_manager.get_employee_names",
                args: { docname: frm.doc.name }
            });
            Object.assign(employee_names, response.message || {});
        } catch (error) {
            console.error("Unable to fetch employee names:", error);
        }
    }

    if (is_read_only) {
        control.$wrapper.find(".control-value")
            .text(get_values().map(v => employee_names[v] || v).join(", "));
        return;
    }

    control.set_pill_html(get_values());
}