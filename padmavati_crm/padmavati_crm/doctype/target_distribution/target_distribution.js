// Copyright (c) 2024, Sanskar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Target Distribution", {
	onload: function (frm) {
		frm.call("get_logged_in_details").then(() => {
			frm.refresh_field("sales_person")
			frm.refresh_field("designation")
		})
	},
	consider_holiday_list(frm) {
		if (frm.doc.state.length > 0) {
			frappe.call({
				method: "frappe.client.get_list",
				args: {
					doctype: "Holiday List",
					filters: {
						custom_geographic_state: frm.doc.state
					},
					fields: ["name"]
				},
				callback: (r) => {
					let response = r.message[0].name;
					frm.set_value("holiday_list", response);
					frm.refresh_field("holiday_list")
				}
			})
		} else {
			frm.set_value("holiday_list", '');
			frm.refresh_field("holiday_list");
		}
	},
	refresh(frm) {
		frm.fields_dict.from_date.datepicker.update({
			minDate: new Date(frappe.datetime.get_today()),
		});
	},
	number_of_repeats(frm) {
		if (frm.doc.number_of_repeats > 1) {
			if (frm.doc.distribution_frequency === "Weekly") {
				frm.call("get_weekend_date").then((r) => {
					frm.set_value("to_date", r.message);
					frm.refresh_field("to_date");
				});
			} else if (frm.doc.distribution_frequency === "Monthly") {
				frm.call("get_monthend_date").then((r) => {
					frm.set_value("to_date", r.message);
					frm.refresh_field("to_date");
				});
			}
		} else {
			if (frm.doc.distribution_frequency === "Weekly") {
				frm.call("get_weekend_date").then((r) => {
					frm.set_value("to_date", r.message);
					frm.refresh_field("to_date");
				});
			} else if (frm.doc.distribution_frequency === "Monthly") {
				// Default case for monthly distribution
				frm.call("get_monthend_date").then((r) => {
					frm.set_value("to_date", r.message);
					frm.refresh_field("to_date");
				});
			}
		}

	},
	from_date(frm) {
		if (frm.doc.distribution_frequency === "Weekly") {
			frm.call("get_weekend_date").then((r) => {
				frm.set_value("to_date", r.message);
				frm.refresh_field("to_date")
			})
		}
		if (frm.doc.distribution_frequency === "Monthly") {
			frm.call("get_monthend_date").then((r) => {
				frm.set_value("to_date", r.message);
				frm.refresh_field("to_date")
			})
		}
	}
});

