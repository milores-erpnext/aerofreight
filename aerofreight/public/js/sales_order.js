frappe.ui.form.on('Sales Order', {
    refresh(frm) {
        console.log("Sales Order Refresh Triggered");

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

        // Administrator can always view the field
        const should_hide = !is_administrator && has_all_roles;

        frm.fields_dict.items.grid.update_docfield_property(
            'valuation_rate',
            'hidden',
            should_hide
        );

        frm.refresh_field('items');
    }
});