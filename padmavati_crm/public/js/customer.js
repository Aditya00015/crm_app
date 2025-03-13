
frappe.ui.form.on('Customer', {

    refresh: function (frm) {
        frm.add_custom_button(__("KYC Request"), function () {
            frappe.model.open_mapped_doc({
                method: "padmavati_crm.padmavati_crm.doctype.kyc_verification.kyc_verification.kyc_verification_request",
                frm: frm
            })
        }, __("Actions"))


        let user_email = frappe.session.user_email;

        if (frm.is_new()) {
            if (frappe.session.logged_in_user !== "Administrator") {
                frappe.db.get_value("Employee", { user_id: user_email }, ["name", "employee_name"])
                    .then(response => {
                        let employee = response.message;
                        if (!employee) {
                            frappe.throw("No employee found for the logged-in user.");
                        }
                        return frappe.db.get_value("Sales Person", { employee: employee.name }, ["name", "custom_employee_designation"]);
                    })
                    .then(response => {
                        let sales_person = response.message;
                        if (!sales_person) {
                            frappe.throw("No sales person found for the employee.");
                        }

                        frm.set_value("custom_sales_person", sales_person.name);
                        frm.refresh_field("custom_sales_person");

                        return frappe.db.get_list("Territory", {
                            filters: { territory_manager: sales_person.name },
                            fields: ["name", "custom_territory_type", "custom_unique_code", "territory_manager"]
                        });
                    })
                    .then(response => {
                        if (!response || response.length === 0) {
                            frappe.throw("No territory found for the sales person.");
                        }

                        let area_territories = response.filter(t => t.custom_territory_type === "Area");

                        if (area_territories.length === 1) {

                            let area_territory = area_territories[0];
                            frm.set_value("territory", area_territory.name);
                            frm.set_value("custom_territory_type", area_territory.custom_territory_type);
                            frm.set_query("territory", function () {
                                return { filters: { "name": ["=", area_territory.name] } };
                            });
                        } else if (area_territories.length > 1) {

                            let area_territory = area_territories[0];
                            frm.set_value("custom_territory_type", "Area");
                            frm.set_query("territory", function () {
                                return {
                                    filters: {
                                        "territory_manager": ["=", area_territory.territory_manager],
                                        "custom_territory_type": ["=", "Area"]
                                    }
                                };
                            });
                        } else {

                            let territory_names = response.map(t => t.name);
                            frm.set_value("custom_territory_type", "Area");
                            frm.set_query("territory", function () {
                                return {
                                    filters: {
                                        "name": ["descendants of", territory_names],
                                        "custom_territory_type": ["=", "Area"]
                                    }
                                };
                            });
                        }

                        frm.refresh_field("territory");
                    })
                    .catch(err => {
                        frappe.msgprint({
                            title: __("Error"),
                            indicator: "red",
                            message: err.message || "An unexpected error occurred."
                        });
                    });
            } else {
                frm.set_value("custom_sales_person", "Sales Team");
                frm.set_value("custom_territory_type", "Area");

                frm.refresh_field("custom_sales_person");
            }
        }

    },
}
)

