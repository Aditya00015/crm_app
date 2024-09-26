
frappe.ui.form.on('Customer', {

    refresh: function (frm) {

        console.log("object");
        if (!frm.is_new()) {
            frm.set_df_property('custom_state', 'read_only', 1);
            frm.set_df_property('custom_district', 'read_only', 1);
            frm.set_df_property('custom_area', 'read_only', 1);
        }
        frm.fields_dict['custom_country'].df.onchange = function () {
            handleCountrySelection(frm);
        };
    
    
        frm.fields_dict['custom_state'].df.onchange = function () {
            handleStateSelection(frm);
        };
    
    
        frm.fields_dict['custom_district'].df.onchange = function () {
            handleDistrictSelection(frm);
        };
    
    
        frm.fields_dict['custom_area'].df.onchange = function () {
            handleAreaSelection(frm);
        };
    },



}
)




function createUserPermission(frm) {
    var sales_person_name = frm.doc.first_name; 
    var user_id = frm.doc.user_id; // Assuming first_name is used as sales_person_name
    

    frappe.call({
        method: 'frappe.client.insert',
        args: {
            doc: {
                doctype: 'User Permission',
                user: user_id,
                allow: 'Sales Person',
                for_value: sales_person_name
            }
        },
        callback: function (r) {
            if (r.message) {
                frappe.show_alert(__('User Permission created successfully.'));
            }
        }
    });
}



function updateParentSalesPerson(frm) {
    var reports_to = frm.doc.reports_to;

    if (reports_to) {
        // Fetch the Sales Person name corresponding to the reports_to employee
        frappe.call({
            method: 'frappe.client.get_list',
            args: {
                doctype: 'Sales Person',
                fields: ['name'],
                filters: { 'employee': reports_to }
            },
            callback: function (r) {
                if (r.message && r.message.length > 0) {
                    var new_parent_sales_person = r.message[0].name;

                    // Now update the existing Sales Person entry for this employee
                    frappe.call({
                        method: 'frappe.client.get_list',
                        args: {
                            doctype: 'Sales Person',
                            fields: ['name'],
                            filters: { 'employee': frm.doc.name }
                        },
                        callback: function (r) {
                            if (r.message && r.message.length > 0) {
                                var sales_person_name = r.message[0].name;

                                // Update the parent_sales_person field
                                frappe.call({
                                    method: 'frappe.client.set_value',
                                    args: {
                                        doctype: 'Sales Person',
                                        name: sales_person_name,
                                        fieldname: 'parent_sales_person',
                                        value: new_parent_sales_person
                                    },
                                    callback: function (r) {
                                        if (r.message) {
                                            frappe.show_alert(__('Sales Person parent updated successfully.'));
                                        }
                                    }
                                });
                            }
                        }
                    });
                }
            }
        });
    }
}

function checkIfEmployeeLinkedWithSalesPerson(frm, callback) {
    console.log("Checking if employee is linked with Sales Person...");

    frappe.call({
        method: 'frappe.client.get_value',
        args: {
            doctype: 'Sales Person',
            filters: { 'employee': frm.doc.name },
            fieldname: 'name'
        },
        callback: function (r) {
            if (r.message && r.message.name) {
                // If a Sales Person is found, pass true to the callback
                callback(true);
            } else {
                // If no Sales Person is found, pass false to the callback
                callback(false);
            }
        }
    });
}

function checkAndCreateSalesPerson(frm) {
    var designation = frm.doc.designation;

    if (designation) {
        frappe.call({
            method: 'frappe.client.get_value',
            args: {
                doctype: 'Designation',
                filters: { 'name': designation },
                fieldname: ['custom_is_salesperson', 'custom_is_parent_sales_person']
            },
            callback: function (r) {
                if (r.message && r.message.custom_is_salesperson) {
                    // Fetch parent sales person if exists
                    getParentSalesPerson(frm, function (parent_sales_person) {
                        // Create new Sales Person entry with 'is_group' based on 'custom_is_parent_sales_person'
                        createSalesPerson(frm, parent_sales_person, r.message.custom_is_parent_sales_person);
                    });
                }
            }
        });
    }
}

function getParentSalesPerson(frm, callback) {
    frappe.call({
        method: 'frappe.client.get_list',
        args: {
            doctype: 'Sales Person',
            fields: ['name'],
            filters: { 'employee': frm.doc.reports_to }
        },
        callback: function (r) {
            if (r.message && r.message.length > 0) {
                // If a Sales Person with the employee field matching exists, use it as parent_sales_person
                callback(r.message[0].name);
            } else {
                // Handle case where no matching Sales Person is found
                callback(null);
            }
        }
    });
}

function createSalesPerson(frm, parent_sales_person, is_parent_sales_person) {
    frappe.call({
        method: 'frappe.client.insert',
        args: {
            doc: {
                doctype: 'Sales Person',
                sales_person_name: frm.doc.first_name,
                parent_sales_person: parent_sales_person || '', // Handle if no parent_sales_person found
                employee: frm.doc.name,
                is_group: is_parent_sales_person ? 1 : 0 // Set 'is_group' based on 'custom_is_parent_sales_person'
            }
        },
        callback: function (r) {
            if (r.message) {
                frappe.show_alert(__('Sales Person record created successfully.'));
            }   
        }
    });
}
function handleCountrySelection(frm) {
    var country_value = frm.doc.custom_country;

    if (country_value) {
        fetchCountryZoneIdAndFilterStates(frm);

        if (!frm.doc.custom_state && !frm.doc.custom_district && !frm.doc.custom_area) {
            updateCountryUniqueId(frm, 'custom_country', 'Country');
        }
    } else {
        frm.set_value('custom_unique_id', '');
    }
}

function handleStateSelection(frm) {
    var state_value = frm.doc.custom_state;

    if (state_value) {
        fetchStateZoneIdAndFilterDistrict(frm);

        if (!frm.doc.custom_district && !frm.doc.custom_area) {
            updateCustomUniqueId(frm, 'custom_state', 'States');
        }
    } else {
        frm.set_value('custom_unique_id', '');
    }
}

function handleDistrictSelection(frm) {
    var district_value = frm.doc.custom_district;

    if (district_value) {
        fetchDistrictZoneIdAndFilterArea(frm);

        if (!frm.doc.custom_area) {
            updateCustomUniqueId(frm, 'custom_district', 'Districts');
        }
    } else if (frm.doc.custom_state) {
        updateCustomUniqueId(frm, 'custom_state', 'States');
    }
}

function handleAreaSelection(frm) {
    var area_value = frm.doc.custom_area;

    if (area_value) {
        updateCustomUniqueId(frm, 'custom_area', 'Area');
    } else if (frm.doc.custom_district) {
        updateCustomUniqueId(frm, 'custom_district', 'Districts');
    } else if (frm.doc.custom_state) {
        updateCustomUniqueId(frm, 'custom_state', 'States');
    } else {
        frm.set_value('custom_unique_id', '');
    }
}

function fetchStateZoneIdAndFilterDistrict(frm) {
    var state_value = frm.doc.custom_state;

    if (state_value) {
        frappe.call({
            method: 'frappe.client.get',
            args: {
                doctype: 'States',
                name: state_value
            },
            callback: function (r) {
                if (r.message && r.message.state_zone_list) {
                    var state_zone_id = r.message.state_zone_list.map(zone => zone.state_zone_id);

                    frm.set_query('custom_district', function () {
                        return {
                            filters: {
                                'state_zone': ['in', state_zone_id]
                            }
                        };
                    });

                    frm.refresh_field('custom_district');
                }
            }
        });
    }
}

function fetchCountryZoneIdAndFilterStates(frm) {
    var country_value = frm.doc.custom_country;

    if (country_value) {
        frappe.call({
            method: 'frappe.client.get',
            args: {
                doctype: 'Country',
                name: country_value
            },
            callback: function (r) {
                if (r.message && r.message.custom_country_zone_list) {
                    var country_zone_ids = r.message.custom_country_zone_list.map(zone => zone.country_zone);

                    frm.set_query('custom_state', function () {
                        return {
                            filters: {
                                'country_zone': ['in', country_zone_ids]
                            }
                        };
                    });

                    frm.refresh_field('custom_state');
                }
            }
        });
    }
}


function fetchDistrictZoneIdAndFilterArea(frm) {
    var district_value = frm.doc.custom_district;

    if (district_value) {
        frappe.call({
            method: 'frappe.client.get',
            args: {
                doctype: 'Districts',
                name: district_value
            },
            callback: function (r) {
                if (r.message && r.message.district_zone_list) {
                    var district_zone_id = r.message.district_zone_list.map(zone => zone.district_zone_id);

                    frm.set_query('custom_area', function () {
                        return {
                            filters: {
                                'district_zone': ['in', district_zone_id]
                            }
                        };
                    });

                    frm.refresh_field('custom_area');
                }
            }
        });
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
                    frm.set_value('custom_unique_id', r.message.unique_code);
                }
            }
        });
    } else {
        frm.set_value('custom_unique_id', '');
    }
}

function updateCountryUniqueId(frm, fieldname, doctype_name) {
    var link_value = frm.doc[fieldname];

    if (link_value) {
        frappe.call({
            method: 'frappe.client.get_value',
            args: {
                doctype: doctype_name,
                filters: { 'name': link_value },
                fieldname: 'custom_country_code'
            },
            callback: function (r) {
                if (r.message) {
                    frm.set_value('custom_unique_id', r.message.custom_country_code);
                }
            }
        });
    } else {
        frm.set_value('custom_unique_id', '');
    }
}
