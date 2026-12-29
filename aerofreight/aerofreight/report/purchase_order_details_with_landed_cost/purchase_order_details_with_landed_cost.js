frappe.query_reports[
	"Purchase Order Details with Landed Cost"
] = {
	filters: [
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			reqd: 1,
			default: frappe.datetime.month_start()
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			reqd: 1,
			default: frappe.datetime.get_today()
		},
		{
			fieldname: "supplier",
			label: __("Supplier"),
			fieldtype: "Link",
			options: "Supplier"
		},
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company"
		},
		{
			fieldname: "purchase_type",
			label: __("Purchase Type"),
			fieldtype: "Select",
			options: ["", "Local", "International"]
		},
		{
			fieldname: "item_code",
			label: __("Item"),
			fieldtype: "Link",
			options: "Item"
		}
	],

	formatter: function (
		value,
		row,
		column,
		data,
		default_formatter
	) {
		value = default_formatter(
			value,
			row,
			column,
			data
		);

		if (data && data.is_total_row) {
			value = `<b>${value}</b>`;
		}

		if (data && data.is_grand_total) {
			value = `<b>${value}</b>`;
		}

		return value;
	},


	after_datatable_render: function (report) {

		report.data.forEach((row, index) => {

			if (row.is_total_row || row.is_grand_total) {

				const row_element = report.wrapper.find(
					`.dt-row[data-row-index="${index}"]`
				);

				const background = row.is_grand_total
					? "#B4C7E7"
					: "#D9EAF7";

				row_element.find(".dt-cell").css({
					"background-color": background,
					"font-weight": "bold"
				});
			}
		});
	},

};

