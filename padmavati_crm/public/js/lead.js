// Custom JS file for Lead Doctype
frappe.ui.form.on('Lead', {

    onload(frm) {
        let user_email = frappe.session.user_email;
        if (frm.is_new()) {
            frappe.db.get_value('Employee', { 'user_id': user_email }, ['name', 'employee_name'])
                .then(response => {
                    let employee = response.message;

                    if (!employee) {
                        frappe.throw("No employee found for the logged-in user.");
                        return;
                    }
                    return frappe.db.get_value('Sales Person', { 'employee': employee.name }, 'sales_person_name');
                })
                .then(response => {
                    let sales_person = response.message;

                    if (!sales_person) {
                        frappe.throw("No sales person found for the employee.");
                        return;
                    }

                    frm.set_value('custom_sales_person', sales_person.sales_person_name);
                    frm.refresh_field("custom_sales_person")

                })
                .catch(err => {
                    console.error(err);
                });
        }

    },
    refresh(frm) {
        if (!frm.is_new()) {
            frm.set_df_property('custom_area', 'read_only', 1);
            frm.set_df_property('custom_society', 'read_only', 1);
            frm.set_df_property('custom_sub_society', 'read_only', 1);
            frm.set_df_property('custom_street', 'read_only', 1);

        }



        frm.fields_dict['custom_area'].df.onchange = function () {
            handleAreaSelection(frm);
        };

        frm.fields_dict['custom_society'].df.onchange = function () {
            handleSocietySelection(frm);
        };
        frm.fields_dict['custom_sub_society'].df.onchange = function () {
            handleSubSocietySelection(frm);
        };

        frm.fields_dict['custom_street'].df.onchange = function () {
            handleStreetSelection(frm);
        };


        // Setting the query for only showing the customer group which has lzead group checked
        frm.set_query("custom_lead_group", function () {
            return {
                "filters": {
                    "custom_is_lead_group": 1
                }
            }
        })
        // Setting button based on the qualification status(In Process)
        if (frm.doc.qualification_status === "In Process") {
            frm.add_custom_button(__("Create Customer", function () {
                console.log("Customer Created")
            }))
        }
    },
    // Fetching the child table from the customer group child table based on the Customer Lead Group 
    custom_lead_group(frm) {
        // Clear the table if custom_lead_group is empty
        if (!frm.doc.custom_lead_group) {
            frm.clear_table('custom_document_checklist');
            frm.refresh_field('custom_document_checklist');
            return;
        }
        // If custom_lead_group has a value, fetch and append mandatory documents
        if (frm.doc.custom_lead_group) {
            frappe.call({
                method: "frappe.client.get",
                args: {
                    doctype: "Customer Group",
                    name: frm.doc.custom_lead_group
                },
                callback: (response) => {
                    if (response.message) {
                        // Clear existing rows before appending new ones
                        frm.clear_table('custom_document_checklist');

                        response.message.custom_document_checklist.forEach(function (doc) {
                            // Only append mandatory rows
                            if (doc.is_mandatory) {
                                var child = frm.add_child('custom_document_checklist');
                                frappe.model.set_value(child.doctype, child.name, 'document_name', doc.required_documents);
                                frappe.model.set_value(child.doctype, child.name, 'document_value', '');
                            }
                        });

                        frm.refresh_field('custom_document_checklist');
                    }
                }
            });
        }
    }
});


// make_customer() {
//     frappe.model.open_mapped_doc({
//         method: "padmavati_crm.padmavati_crm.public.py.lead.make_customer",
//         frm: cur_frm,
//     });
// }

function handleAreaSelection(frm) {
    var custom_area = frm.doc.custom_area;

    if (custom_area) {
        fetchAreaZoneIdAndFilterSociety(frm);

        if (!frm.doc.custom_society && !frm.doc.custom_sub_society && !frm.doc.custom_street) {
            updateCustomUniqueId(frm, 'custom_area', 'Area');
        }
    } else {
        frm.set_value('custom_unique_code', '');
    }
}
function handleSocietySelection(frm) {
    var custom_society = frm.doc.custom_society;

    if (custom_society) {
        frm.set_query('custom_sub_society', function () {
            return {
                filters: {
                    'society': ['in', custom_society]
                }
            };
        });

        if (!frm.doc.custom_sub_society && !frm.doc.custom_street) {
            updateCustomUniqueId(frm, 'custom_society', 'Society');
        }
    } else if (frm.doc.custom_area) {
        updateCustomUniqueId(frm, 'custom_area', 'Area');
    }

    else {
        frm.set_value('custom_unique_code', '');
    }
}


function handleSubSocietySelection(frm) {
    var custom_sub_society = frm.doc.custom_sub_society;

    if (custom_sub_society) {
        frm.set_query('custom_street', function () {
            return {
                filters: {
                    'sub_society': ['in', custom_sub_society]
                }
            };
        });

        if (!frm.doc.custom_street) {
            updateCustomUniqueId(frm, 'custom_sub_society', 'Sub Society');
        }
    } else if (frm.doc.custom_society) {
        updateCustomUniqueId(frm, 'custom_society', 'Society');
    } else if (frm.doc.custom_area) {
        updateCustomUniqueId(frm, 'custom_area', 'Area');
    }

    else {
        frm.set_value('custom_unique_code', '');
    }
}

function handleStreetSelection(frm) {
    var custom_street = frm.doc.custom_street;

    if (custom_street) {
        updateCustomUniqueId(frm, 'custom_street', 'Street');
    } else if (frm.doc.custom_sub_society) {
        updateCustomUniqueId(frm, 'custom_sub_society', 'Sub Society');
    }
    else if (frm.doc.custom_society) {
        updateCustomUniqueId(frm, 'custom_society', 'Society');
    } else if (frm.doc.custom_area) {
        updateCustomUniqueId(frm, 'custom_area', 'Area');
    }
    else {
        frm.set_value('custom_unique_code', '');
    }
}

function updateCustomUniqueId(frm, fieldname, doctype_name) {
    var link_value = frm.doc[fieldname];

    if (link_value) {
        frappe.call({
            method: 'frappe.client.get_value',
            args: {
                doctype: doctype_name,
                filters: { 'name': link_value },
                fieldname: 'unique_code'
            },
            callback: function (r) {
                if (r.message) {
                    frm.set_value('custom_unique_code', r.message.unique_code);
                }
            }
        });
    } else {
        frm.set_value('custom_unique_code', '');
    }
}

function fetchAreaZoneIdAndFilterSociety(frm) {
    var area_value = frm.doc.custom_area;

    if (area_value) {
        frappe.call({
            method: 'frappe.client.get',
            args: {
                doctype: 'Area',
                name: area_value
            },
            callback: function (r) {
                if (r.message && r.message.area_zone_list) {
                    var area_zone_ids = r.message.area_zone_list.map(zone => zone.area_zone_id);

                    frm.set_query('custom_society', function () {
                        return {
                            filters: {
                                'area_zone': ['in', area_zone_ids]
                            }
                        };
                    });

                    frm.refresh_field('custom_society');
                }
            }
        });
    }
}


// function fetchSubSocietyAndFilterSubSociety(frm) {
//     var society_value = frm.doc.custom_society;
//     frm.set_query('custom_sub_society', function () {
//         return {
//             filters: {
//                 'society': ['in', society_value]
//             }
//         };
//     });

//     // if (society_value) {
//     //     frappe.call({
//     //         method: 'frappe.client.get',
//     //         args: {
//     //             doctype: 'Society',
//     //             name: society_value
//     //         },
//     //         callback: function (r) {
//     //             if (r.message && r.message.sub_society_list) {
//     //                 var sub_society_ids = r.message.sub_society_list.map(zone => zone.sub_society_id);

//     //                 frm.set_query('custom_sub_society', function () {
//     //                     return {
//     //                         filters: {
//     //                             'society': ['in', "9111111-Surya nagar"]
//     //                         }
//     //                     };
//     //                 });

//     //                 frm.refresh_field('custom_sub_society');
//     //             }
//     //         }
//     //     });
//     // }
// }