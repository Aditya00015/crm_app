// Copyright (c) 2024, Sanskar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Target Distribution", {
	onload: function (frm) {
		if (frm.is_new()) {
			frm.call("get_logged_in_details").then(() => {
				frm.refresh_field("sales_person")
				frm.refresh_field("designation")
			})
		}
		frm.set_df_property("distribution_duration_days", "description", "Excluding Sundays")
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
	include_sundays(frm) {
		if (frm.doc.to_date.length > 0) {
			frm.call("get_the_total_days_of_distribution").then((r) => {
				frm.set_value("distribution_duration_days", r.message.length);
				frm.set_value("distribution_durationdays", r.message.length)
				frm.refresh_field("distribution_duration_days")
				frm.refresh_field("distribution_durationdays")
			})
		}
		if (frm.doc.include_sundays === 1) {
			frm.set_df_property("distribution_duration_days", "description", "Including Sundays")
		} else {
			frm.set_df_property("distribution_duration_days", "description", "Excluding Sundays")
		}
	},
	consider_holiday_list(frm) {
		if (frm.doc.state.length > 0 && frm.doc.consider_holiday_list === 1) {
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
	},
	distribution_frequency(frm) {
		if (frm.doc.distribution_frequency === "Weekly" || frm.doc.distribution_frequency === "Monthly") {
			frm.set_df_property("to_date", "read_only", 1)
		} else {
			frm.set_df_property("to_date", "read_only", 0)
		}
		if (frm.doc.distribution_frequency === "Weekly" && frm.doc.from_date.length > 0) {
			frm.set_value("number_of_repeats", 1)
			frm.call("get_weekend_date").then((r) => {
				frm.set_value("to_date", r.message);
				frm.refresh_field("to_date")
			});
			frm.refresh_field("number_of_repeats")
		}
		if (frm.doc.distribution_frequency === "Monthly" && frm.doc.from_date.length > 0) {
			frm.set_value("number_of_repeats", 1)
			frm.call("get_monthend_date").then((r) => {
				frm.set_value("to_date", r.message);
				frm.refresh_field("to_date")
			})
			frm.refresh_field("number_of_repeats")
		}
		if (frm.doc.distribution_frequency === "Daily" && frm.doc.from_date.length > 0) {
			frm.set_value("to_date", "")
			frm.refresh_field("to_date")
		}
	},
	to_date(frm) {
		if (frm.doc.to_date.length > 0) {
			frm.call("get_the_total_days_of_distribution").then((r) => {
				frm.set_value("distribution_duration_days", r.message.length);
				frm.set_value("distribution_durationdays", r.message.length)
				frm.refresh_field("distribution_duration_days")
				frm.refresh_field("distribution_durationdays")
			})
		}
		if (frm.doc.include_sundays === 1) {
			frm.set_df_property("distribution_duration_days", "description", "Including Sundays")
		} else {
			frm.set_df_property("distribution_duration_days", "description", "Excluding Sundays")
		}
	}
});






// Child Table Filters Logic
frappe.ui.form.on("Target Distribution Table", {
	item_group_add: function (frm, cdt, cdn) {
		let row = locals[cdt][cdn];
		frm.fields_dict['item_group'].grid.get_field('item_group').get_query = function () {
			return {
				filters: [
					["Item Group", "custom_brand", "=", row.brand],
				]
			};
		};
		frm.fields_dict['item_group'].grid.get_field('uom').get_query = function () {
			return {
				filters: [
					["UOM", "name", "in", ["Nos", "Box", "Litre"]],
				]
			};
		};
	}
});
frappe.ui.form.on("Sales Person Distribution Table", {
	distribution_table_add: function (frm, cdt, cdn) {
		let row = locals[cdt][cdn];
		let brands = frm.doc.item_group.map(target_row => target_row.brand);
		frm.fields_dict['distribution_table'].grid.get_field('sales_person').get_query = function () {
			return {
				filters: [
					["Sales Person", "custom_employee_designation", "=", row.designation],
				]
			}
		}
		frm.fields_dict['distribution_table'].grid.get_field('brand').get_query = function () {
			return {
				filters: [
					["Brand", "name", "in", brands]
				]
			};
		};
		frm.fields_dict['distribution_table'].grid.get_field('item_group').get_query = function () {
			return {
				filters: [
					["Item Group", "custom_brand", "=", row.brand],
				]
			};
		};
	}
});
frappe.ui.form.on("Sales Person Lead Distribution", {
	sales_person_lead_distribution_add: function (frm, cdt, cdn) {
		let row = locals[cdt][cdn];
		let brands = frm.doc.item_group.map(target_row => target_row.brand);
		frm.fields_dict['sales_person_lead_distribution'].grid.get_field('sales_person').get_query = function () {
			return {
				filters: [
					["Sales Person", "custom_employee_designation", "=", row.designation],
				]
			}
		}
	}
});



