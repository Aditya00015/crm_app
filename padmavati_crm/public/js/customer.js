
frappe.ui.form.on('Customer', {

    refresh: function (frm) {
        frm.add_custom_button(__("KYC Request"), function () {
            frappe.model.open_mapped_doc({
                method: "padmavati_crm.padmavati_crm.doctype.kyc_verification.kyc_verification.kyc_verification_request",
                frm: frm
            })
        },__("Actions"))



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
    },



}
)



function handleAreaSelection(frm) {
    var custom_area = frm.doc.custom_area;

    if (custom_area) {
        fetchAreaZoneIdAndFilterSociety(frm);

        if (!frm.doc.custom_society && !frm.doc.custom_sub_society && !frm.doc.custom_street) {
            updateCustomUniqueId(frm, 'custom_area', 'Area');
        }
    } else {
        frm.set_value('custom_unique_id', '');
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
        frm.set_value('custom_unique_id', '');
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
        frm.set_value('custom_unique_id', '');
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
        frm.set_value('custom_unique_id', '');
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