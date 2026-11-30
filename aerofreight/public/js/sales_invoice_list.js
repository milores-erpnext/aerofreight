// frappe.listview_settings["Sales Invoice"] = {
//     onload(listview) {
//         listview.page.add_actions_menu_item(__("Print GTA"), () => {
//             const names = listview.get_checked_items(true);
//             if (!names.length) return frappe.msgprint(__("Select invoices first"));
//             const url = "/api/method/aerofreight.aerofreight.api.download_invoices_zip?names=" +
//                 encodeURIComponent(JSON.stringify(names)) +
//                 "&print_format=Standard";
//             window.open(url);
//         });
//     }
// };

frappe.listview_settings["Sales Invoice"] = {
    onload(listview) {
        listview.page.add_actions_menu_item(__("Print GTA"), () => {
            const docs = listview.get_checked_items(); // full docs (need docstatus), not just names
            print_gta(listview.doctype, docs);
        });
    },
};

function print_gta(doctype, docs) {
    const MAX_PRINT_LIMIT = 500;
    const print_settings = frappe.model.get_doc(":Print Settings", "Print Settings");
    const allow_draft = cint(print_settings.allow_print_for_draft);
    const allow_cancelled = cint(print_settings.allow_print_for_cancelled);
    const is_submittable = frappe.model.is_submittable(doctype);
    const bulk_ops = new frappe.ui.BulkOperations({ doctype });
    const letterheads = bulk_ops.get_letterhead_options();

    if (!docs.length) {
        frappe.msgprint(__("Select atleast 1 record for printing"));
        return;
    }

    const valid_docs = docs.filter(
        (d) =>
            !is_submittable ||
            d.docstatus === 1 ||
            (allow_cancelled && d.docstatus == 2) ||
            (allow_draft && d.docstatus == 0) ||
            frappe.user.has_role("Administrator")
    );

    if (valid_docs.length !== docs.length) {
        frappe.msgprint(__("You selected Draft or Cancelled documents"));
        return;
    }
    if (valid_docs.length > MAX_PRINT_LIMIT) {
        frappe.msgprint(__("You can only print upto {0} documents at a time", [MAX_PRINT_LIMIT]));
        return;
    }

    const names = valid_docs.map((d) => d.name);
    const print_formats = frappe.meta.get_print_formats(doctype);

    const dialog = new frappe.ui.Dialog({
        title: __("Print GTA"),
        fields: [
            {
                fieldtype: "Select",
                label: __("Letter Head"),
                fieldname: "letter_sel",
                options: letterheads,
                default: letterheads[0],
            },
            {
                fieldtype: "Select",
                label: __("Print Format"),
                fieldname: "print_sel",
                options: print_formats,
                default: print_formats.includes("Standard")
                    ? "Standard"
                    : frappe.get_meta(doctype).default_print_format,
            },
            {
                fieldtype: "Select",
                label: __("Page Size"),
                fieldname: "page_size",
                options: frappe.meta.get_print_sizes(),
                default: print_settings.pdf_page_size,
            },
            {
                fieldtype: "Float",
                label: __("Page Height (in mm)"),
                fieldname: "page_height",
                depends_on: 'eval:doc.page_size == "Custom"',
                default: print_settings.pdf_page_height,
            },
            {
                fieldtype: "Float",
                label: __("Page Width (in mm)"),
                fieldname: "page_width",
                depends_on: 'eval:doc.page_size == "Custom"',
                default: print_settings.pdf_page_width,
            },
        ],
    });

    dialog.set_primary_action(__("Print"), (args) => {
        if (!args) return;

        const with_letterhead = args.letter_sel == __("No Letterhead") ? 0 : 1;
        const print_format =
            args.print_sel || frappe.get_meta(doctype).default_print_format;

        let pdf_options;
        if (args.page_size === "Custom") {
            if (!args.page_height || !args.page_width) {
                frappe.throw(__("Page height and width cannot be zero"));
            }
            pdf_options = JSON.stringify({
                "page-height": args.page_height,
                "page-width": args.page_width,
            });
        } else {
            pdf_options = JSON.stringify({ "page-size": args.page_size });
        }

        const url =
            "/api/method/aerofreight.aerofreight.api.download_invoices_zip?" +
            "names=" + encodeURIComponent(JSON.stringify(names)) +
            "&print_format=" + encodeURIComponent(print_format) +
            "&no_letterhead=" + (with_letterhead ? "0" : "1") +
            "&letterhead=" + encodeURIComponent(args.letter_sel) +
            "&options=" + encodeURIComponent(pdf_options);

        const w = window.open(url);
        if (!w) frappe.msgprint(__("Please enable pop-ups"));

        dialog.hide();
    });

    dialog.show();
}
