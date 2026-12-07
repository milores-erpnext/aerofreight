frappe.ui.form.on("Stock Settings", {
	setup(frm) {
		frm.set_query("custom_stock_frozen_warehouse", () => {
			const filters = { is_group: ["in", [0, 1]] };
			if (frm.doc.custom_stock_frozen_company) {
				filters.company = frm.doc.custom_stock_frozen_company;
			}
			return { filters };
		});
	},

	stock_frozen_upto(frm) {
		if (!frm.doc.stock_frozen_upto) {
			frm.set_value("custom_company_stock_frozen", 0);
		}
	},

	custom_company_stock_frozen(frm) {
		if (!frm.doc.custom_company_stock_frozen) {
			frm.set_value("custom_stock_frozen_companies", []);
			frm.set_value("custom_stock_frozen_warehouses", []);
		}
	},

	custom_stock_frozen_companies(frm) {
		// warehouses depend on the selected companies
		frm.set_value("custom_stock_frozen_warehouses", []);
	},
});