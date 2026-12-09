// Copyright (c) 2026, Milores and contributors
// For license information, please see license.txt

// frappe.query_reports["Item Movement Analysis"] = {
// 	filters: [
// 		// {
// 		// 	"fieldname": "my_filter",
// 		// 	"label": __("My Filter"),
// 		// 	"fieldtype": "Data",
// 		// 	"reqd": 1,
// 		// },
// 	],
// };

frappe.query_reports["Item Movement Analysis"] = {
	filters: [
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options:"Company"
			// fieldtype: "MultiSelectList",
			// get_data: function (txt) {
			// 	return frappe.db.get_link_options("Company", txt);
			// },
		},
		{
			fieldname: "warehouse",
			label: __("Warehouse"),
			fieldtype: "Link",
			options: "Warehouse"
			// fieldtype: "MultiSelectList",
			// get_data: function (txt) {
			// 	return frappe.db.get_link_options("Warehouse", txt, { is_group: 0 });
			// },
		},
		{
			fieldname: "item_group",
			label: __("Item Group"),
			fieldtype: "Link",
			options: "Item Group",
		},
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: frappe.datetime.add_months(frappe.datetime.get_today(), -6),
			reqd: 1,
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
			reqd: 1,
		},
				{
			fieldname: "fast_percent",
			label: __("Fast Moving % (top items)"),
			fieldtype: "Float",
			default: 20,
			reqd: 1,
		},
		{
			fieldname: "slow_percent",
			label: __("Slow Moving % (bottom items)"),
			fieldtype: "Float",
			default: 30,
			reqd: 1,
		},
	],

	formatter: function (value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "category" && data) {
			const colors = {
				"Fast Moving": "green",
				"Average Moving": "orange",
				"Slow Moving": "red",
			};
			const color = colors[data.category];
			if (color) {
				value = `<span class="indicator-pill ${color}">${data.category}</span>`;
			}
		}
		return value;
	},
};
