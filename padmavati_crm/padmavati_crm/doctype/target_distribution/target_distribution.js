// Copyright (c) 2024, Sanskar and contributors
// For license information, please see license.txt


let debounceTimeout;
frappe.ui.form.on("Target Distribution", {
	onload: function (frm) {
		if (frm.is_new()) {
			frm.call("get_logged_in_details").then(() => {
				frm.refresh_field("sales_person")
				frm.refresh_field("designation")
			})
		}
		if (frm.doc.allocation_record) {
			if (debounceTimeout) {
				clearTimeout(debounceTimeout);
			}
			debounceTimeout = setTimeout(() => {
				frm.fields_dict.from_date.datepicker.update({
					minDate: new Date(frm.doc.from_date),
				});
				frm.fields_dict.to_date.datepicker.update({
					maxDate: new Date(frm.doc.to_date),
				});
				frm.set_df_property("target_priority", "read_only", 1);
				frm.set_df_property("item_group", "read_only", 1);
				frm.set_df_property("target", "read_only", 1);
			}, 300)
		}
		update_description_property(frm)
	},
	refresh(frm) {

		frm.call("get_area_allocated_for_sales_person").then((response) => {
            const areaData = response.message;
            console.log(areaData);

            function setFieldQueryAndVisibility(fieldName, dataArray) {
                if (dataArray && dataArray.length > 0) {
					console.log("object");
                    frm.set_query(fieldName, function () {
                        return {
                            filters: {
                                'name': ['in', dataArray]  
                            }
                        };
                    });
                    frm.set_df_property(fieldName, 'hidden', false);  
                } else {
                    // frm.set_df_property(fieldName, 'hidden', true);  
                }
            }

            setFieldQueryAndVisibility('country', areaData.country);
            setFieldQueryAndVisibility('country_zone', areaData.country_zone);
            setFieldQueryAndVisibility('state', areaData.state);
            setFieldQueryAndVisibility('state_zone', areaData.state_zone);
            setFieldQueryAndVisibility('district', areaData.district);
            setFieldQueryAndVisibility('district_zone', areaData.district_zone);
            setFieldQueryAndVisibility('area', areaData.area);
            setFieldQueryAndVisibility('area_zone', areaData.area_zone);
            setFieldQueryAndVisibility('society', areaData.society);
            setFieldQueryAndVisibility('sub_society', areaData.sub_society);
            setFieldQueryAndVisibility('street', areaData.street);

        }).catch((error) => {
            console.error("Error fetching area allocations:", error);
        });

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
		update_description_property(frm)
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
					frm.refresh_field("holiday_list");
					if (debounceTimeout) {
						clearTimeout(debounceTimeout);
					}

					debounceTimeout = setTimeout(() => {
						frm.call("get_the_total_days_of_distribution").then((r) => {
							frm.set_value("distribution_duration_days", r.message.length);
							frm.set_value("distribution_durationdays", r.message.length)
							frm.refresh_field("distribution_duration_days")
							frm.refresh_field("distribution_durationdays")
						})
					}, 300);
				}
			});
		} else {
			frm.set_value("holiday_list", '');
			frm.refresh_field("holiday_list");
			frm.call("get_the_total_days_of_distribution").then((r) => {
				frm.set_value("distribution_duration_days", r.message.length);
				frm.set_value("distribution_durationdays", r.message.length)
				frm.refresh_field("distribution_duration_days")
				frm.refresh_field("distribution_durationdays")
			})
		}
		update_description_property(frm)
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
			frm.set_value("distribution_duration_days", 0)
			frm.set_value("distribution_durationdays", 0)
			frm.refresh_field("distribution_duration_days")
			frm.refresh_field("distribution_durationdays")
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
		if (frm.doc.include_sundays === 1 && frm.doc.consider_holiday_list === 1) {
			frm.set_df_property("distribution_duration_days", "description", "Including Sundays and considered Holidays")
			frm.set_df_property("distribution_durationdays", "description", "Including Sundays and considered Holidays")
			frm.refresh_field("distribution_duration_days")
			frm.refresh_field("distribution_durationdays")
		} else if (frm.doc.include_sundays === 1 && frm.doc.consider_holiday_list === 0) {
			frm.set_df_property("distribution_duration_days", "description", "Including Sundays, and didn`t consider Holidays")
			frm.set_df_property("distribution_durationdays", "description", "Including Sundays, and didn`t consider Holidays")
			frm.refresh_field("distribution_duration_days")
			frm.refresh_field("distribution_durationdays")
		} else if (frm.doc.consider_holiday_list === 1 && frm.doc.include_sundays === 0) {
			frm.set_df_property("distribution_duration_days", "description", "Considered Holidays and excluded Sundays")
			frm.set_df_property("distribution_durationdays", "description", "Considered Holidays and excluded Sundays")
			frm.refresh_field("distribution_duration_days")
			frm.refresh_field("distribution_durationdays")
		}
	},
	fetch_sales_person(frm) {
		fetch_sales_person_common(
			frm,
			"padmavati_crm.padmavati_crm.doctype.target_distribution.target_distribution.get_sales_person_details",
			"itemGroupDetails",
			"distribution_table",
			"itemData",
			"item_group"
		);
	},
	lead_fetch_sales_person(frm) {
		fetch_sales_person_common(
			frm,
			"padmavati_crm.padmavati_crm.doctype.target_distribution.target_distribution.get_lead_sales_person_details",
			"leadDetails",
			"sales_person_lead_distribution",
			"leadData",
			"target"
		);
	}
});

//  ***************************************************************************************************************************** //
// *****************************************************MultiSelect Dialog Function************************************************ //
function fetch_sales_person_common(frm, method, detailsKey, tableName, childDataKey, targetField) {
	let dialog = new frappe.ui.form.MultiSelectDialog({
		doctype: "Sales Person",
		target: frm,
		setters: {
			custom_employee_designation: frm.doc.designation_for_distribution,
		},
		primary_action_label: "Set Sales Persons",
		action(selections) {
			let selected_sales_persons = selections.map(selection => selection);

			frappe.call({
				method: method,
				args: {
					sales_person: selected_sales_persons,
					[detailsKey]: JSON.stringify(frm.doc[targetField])
				},
				callback: (r) => {
					if (r.message) {
						const salesPersons = r.message;
						const firstDesignation = salesPersons[0].designation;
						const differentDesignation = salesPersons.some(data => data.designation !== firstDesignation);

						if (differentDesignation) {
							frappe.throw(__('All selected sales persons must have the same designation.'));
						} else {
							salesPersons.forEach(data => {
								data[childDataKey].forEach(item => {
									frm.add_child(tableName, {
										designation: data.designation,
										sales_person: data.name,
										target: item.target || undefined,
										brand: item.brand || undefined,
										item_group: item.item_group || undefined,
										uom: item.uom || undefined,
										quantity: item.quantity || undefined
									});
								});
							});
							frm.refresh_field(tableName);
						}
					} else {
						frappe.warn("No response received");
					}
				},
			});

			dialog.dialog.hide();
		}
	});
}


//  ***************************************************************************************************************************** //
// *****************************************************Child Table Filters Logic************************************************ //
frappe.ui.form.on("Target Distribution Table", {
	item_group_add: function (frm, cdt, cdn) {
		let row = locals[cdt][cdn];
		// console.log(row);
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
	},
	quantity_per_day: function (frm, cdt, cdn) {
		let row = locals[cdt][cdn];
		row.quantity = frm.doc.distribution_duration_days * row.quantity_per_day;
		frm.refresh_field("item_group");
	}
});
frappe.ui.form.on("Sales Person Distribution Table", {
	distribution_table_add: function (frm, cdt, cdn) {
		let row = locals[cdt][cdn];
		let brands = frm.doc.item_group.map(target_row => target_row.brand);
		let uom = frm.doc.item_group.map(target_row => target_row.uom);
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
		frm.fields_dict['distribution_table'].grid.get_field('uom').get_query = function () {
			return {
				filters: [
					["UOM", "name", "in", uom]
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
frappe.ui.form.on("Lead Distribution", {
	per_day_target: function (frm, cdt, cdn) {
		let row = locals[cdt][cdn];
		row.target = frm.doc.distribution_duration_days * row.per_day_target;
		frm.refresh_field("target");
	}
})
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


//  ***************************************************************************************************************************** //
// *****************************************************Helper Functions************************************************ //
function update_description_property(frm) {
	if (frm.doc.include_sundays === 1 && frm.doc.consider_holiday_list === 0) {
		frm.set_df_property("distribution_duration_days", "description", "Including Sundays, didn`t consider Holidays")
		frm.set_df_property("distribution_durationdays", "description", "Including Sundays, didn`t consider Holidays")
		frm.refresh_field("distribution_duration_days")
		frm.refresh_field("distribution_durationdays")
	} else if (frm.doc.include_sundays === 1 && frm.doc.consider_holiday_list === 1) {
		frm.set_df_property("distribution_duration_days", "description", "Including Sundays and considered Holidays")
		frm.set_df_property("distribution_durationdays", "description", "Including Sundays and considered Holidays")
		frm.refresh_field("distribution_duration_days")
		frm.refresh_field("distribution_durationdays")
	} else if (frm.doc.include_sundays === 0 && frm.doc.consider_holiday_list === 1) {
		frm.set_df_property("distribution_duration_days", "description", "Excluding Sundays, considered Holidays")
		frm.set_df_property("distribution_durationdays", "description", "Excluding Sundays, considered Holidays")
		frm.refresh_field("distribution_duration_days")
		frm.refresh_field("distribution_durationdays")
	} else if (frm.doc.include_sundays === 0 && frm.doc.consider_holiday_list === 0) {
		frm.set_df_property("distribution_duration_days", "description", "Excluding Sundays, Holidays aren`t considered.")
		frm.set_df_property("distribution_durationdays", "description", "Excluding Sundays, Holidays aren`t considered.")
		frm.refresh_field("distribution_duration_days")
		frm.refresh_field("distribution_durationdays")
	}
}