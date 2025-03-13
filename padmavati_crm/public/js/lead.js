// Custom JS file for Lead Doctype
frappe.ui.form.on('Lead', {

    refresh(frm) {
        if (frm.doc.qualification_status === 'In Process') {
            frm.add_custom_button(__('Create Customer'), function () {});
        }
    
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
    
                        frm.set_query("custom_lead_group", function () {
                            return {
                                query: "padmavati_crm.controllers.queries.lead_query",
                                filters: {
                                    custom_is_lead_group: 1,
                                    salesPersonDesignation: sales_person.custom_employee_designation
                                }
                            };
                        });
    
                        frm.set_value("custom_sales_person", sales_person.name);
                        frm.refresh_field("custom_sales_person");
    
                        return frappe.db.get_list("Territory", {
                            filters: { territory_manager: sales_person.name },
                            fields: ["name", "custom_territory_type", "custom_unique_code","territory_manager"]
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
    
    
  // Fetching the child table from the customer group child table based on the Customer Lead Group
  custom_lead_group(frm) {
    // Clear the table if custom_lead_group is empty
    if (!frm.doc.custom_lead_group) {
      frm.clear_table('custom_document_checklist')
      frm.refresh_field('custom_document_checklist')
      return
    }
    // If custom_lead_group has a value, fetch and append mandatory documents
    if (frm.doc.custom_lead_group) {
      frappe.call({
        method: 'frappe.client.get',
        args: {
          doctype: 'Customer Group',
          name: frm.doc.custom_lead_group
        },
        callback: response => {
          if (response.message) {
            // Clear existing rows before appending new ones
            frm.clear_table('custom_document_checklist')

            response.message.custom_document_checklist.forEach(function (doc) {
              // Only append mandatory rows
              if (doc.is_mandatory) {
                var child = frm.add_child('custom_document_checklist')
                frappe.model.set_value(
                  child.doctype,
                  child.name,
                  'document_name',
                  doc.required_documents
                )
                frappe.model.set_value(
                  child.doctype,
                  child.name,
                  'document_value',
                  ''
                )
              }
            })

            frm.refresh_field('custom_document_checklist')
          }
        }
      })
    }
  }
})


/**
 * Recursively fetch all nested territories based on parentTerritories hierarchy.
 * @param {String} parentTerritory - The starting territory (sales person's territory).
 * @param {Array} parentTerritories - List of territory types (excluding "Area").
 * @returns {Promise<Array>} - A list of Area territories.
 */
function getNestedTerritories(parentTerritory, parentTerritories) {
  return new Promise((resolve, reject) => {
    console.log(parentTerritory, parentTerritories);
      let currentType = parentTerritories.shift(); // Get first type (e.g., District)

      if (!currentType) {
          return resolve([]); // No more levels to process
      }

      frappe.call({
          method: "frappe.client.get_list",
          args: {
              doctype: "Territory",
              filters: {
                  custom_parent_territory_type: currentType,
                  parent_territory: parentTerritory
              },
              fields: ["name"]
          }
      }).then(response => {
        console.log("response",response);
          if (response.message && response.message.length > 0) {
              let childTerritories = response.message.map(t => t.name);
              console.log(`Territories under ${parentTerritory} (Type: ${currentType}):`, childTerritories);

              // If we have more levels to process, recurse deeper
              if (parentTerritories.length > 0) {
                  let nestedPromises = childTerritories.map(child => getNestedTerritories(child, [...parentTerritories]));
                  
                  return Promise.all(nestedPromises).then(results => {
                      return resolve(results.flat());
                  });
              } else {
                  // Last level before "Area", return collected territories
                  return resolve(childTerritories);
              }
          } else {
              return resolve([]); // No child territories found
          }
      }).catch(err => reject(err));
  });
}