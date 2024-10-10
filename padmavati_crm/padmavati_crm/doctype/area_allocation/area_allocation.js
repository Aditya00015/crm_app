var allDoctypeList;
var nonEmptyDoctypeList;
var bypassStateLogic = false;  // Flag to control state logic execution
var skipStateLogic = false; // Flag to skip state logic when called from country_zone

var fieldMapping = {
    "Country Zone": "country_zone",
    "State Zone": "state_zone",
    "Districts": "district",
    "District Zone": "district_zone",
    "Area": "area",
    "Area Zone": "area_zone",
    "Society": "society",
    "Sub Society": "sub_society",
    "Street": "street"
};


// frappe.ui.form.on('Location List', { // Replace 'Location List' with your actual child table doctype name
//     sales_person: function(frm, cdt, cdn) {
//         const child_row = locals[cdt][cdn];
//         //console.log("child tab");

//         // If the sales_person field is filled, create a new Area Allocation document
//         if (child_row.sales_person) {
//             const new_area_allocation = frappe.model.get_new_doc("Area Allocation"); // Replace "Area Allocation" with your actual doctype name
            
//             // Set the owner to the selected sales_person
//             new_area_allocation.sales_person = child_row.sales_person;

//             // Add any additional fields you need to set in the new document
//             // new_area_allocation.some_other_field = "value"; // Example for other fields

//             // Save the new document
//             frappe.db.insert(new_area_allocation).then(() => {
//                 frappe.msgprint(__('New Area Allocation document created successfully'));
//             }).catch(err => {
//                 console.error(err);
//                 frappe.msgprint(__('Error creating Area Allocation document'));
//             });
//         }
//     }
// });


frappe.ui.form.on("Area Allocation", {
    after_save: function(frm) {
        // Array of fields to check and set as read-only
        const fieldsToCheck = [
            { field: 'country_zone', condition: frm.doc.country_zone },
            { field: 'state', condition: frm.doc.some_other_field },
            { field: 'state_zone', condition: frm.doc.some_other_field },
            { field: 'district', condition: frm.doc.some_other_field },
            { field: 'district_zone', condition: frm.doc.some_other_field },
            { field: 'area', condition: frm.doc.some_other_field },
            { field: 'area_zone', condition: frm.doc.some_other_field },
            { field: 'society', condition: frm.doc.some_other_field },
            { field: 'sub_society', condition: frm.doc.some_other_field },
            { field: 'street', condition: frm.doc.some_other_field }
        ];

        // Loop through the fields to check conditions
        for (const { field, condition } of fieldsToCheck) {
            if (condition) {
                frm.set_df_property(field, 'read_only', 1);
                frm.refresh_field(field);
            }
        }
    },
    // after_save(frm) {
    //     // Iterate through each child row in 'location_list'
    //     frm.doc.location_list.forEach(child_row => {
    //         // Check if sales_person is filled
    //         if (child_row.sales_person) {
    //             // Create a new document in the Area Allocation doctype
    //             const new_area_allocation = frappe.model.get_new_doc("Area Allocation");

    //             // Set the owner to the selected sales_person
    //             new_area_allocation.sales_person = child_row.sales_person;

    //             // Add any additional fields you need to set in the new document
    //             // Example: new_area_allocation.some_other_field = "value"; // Set additional fields as necessary

    //             // Save the new document
    //             frappe.db.insert(new_area_allocation).then(() => {
    //                 frappe.msgprint(__('New Area Allocation document created successfully'));
    //             }).catch(err => {
    //                 console.error(err);
    //                 frappe.msgprint(__('Error creating Area Allocation document'));
    //             });
    //         }
    //     });
    // },
    onload(frm) {
        frm.call("fetch_location_settings").then((r) => {
            allDoctypeList = r.message.allDoctypes;
            nonEmptyDoctypeList = r.message.nonEmptyDoctypes;
            //console.log("allDoctypeList", allDoctypeList);
            //console.log("nonEmptyDoctypeList", nonEmptyDoctypeList);
        });

        if (frm.is_new()) {
            refreshSalesPerson(frm);
        }
    },
    refresh(frm) {

        if (frm.is_new()) {
            refreshSalesPerson(frm);
        }

        const fieldsToCheck = [
            { field: 'country_zone', condition: frm.doc.country_zone },
            { field: 'state', condition: frm.doc.some_other_field },
            { field: 'state_zone', condition: frm.doc.some_other_field },
            { field: 'district', condition: frm.doc.some_other_field },
            { field: 'district_zone', condition: frm.doc.some_other_field },
            { field: 'area', condition: frm.doc.some_other_field },
            { field: 'area_zone', condition: frm.doc.some_other_field },
            { field: 'society', condition: frm.doc.some_other_field },
            { field: 'sub_society', condition: frm.doc.some_other_field },
            { field: 'street', condition: frm.doc.some_other_field }
        ];

        // Loop through the fields to check conditions and set read-only
        for (const { field, condition } of fieldsToCheck) {
            if (condition) {
                frm.set_df_property(field, 'read_only', 1);
                frm.refresh_field(field);
            }
        }
        

        // for a add value in child table 
        frm.add_custom_button(__('Fetch Location'), () => {

            const field_mapping = [
                { parent_field: 'country', child_field: 'country_zone', method: 'fetch_CountryZone', result_key: 'custom_country_zone_list', location_key: 'zone_code', location_name_key: 'country_zone_name' },
                { parent_field: 'country_zone', child_field: 'state', method: 'fetch_states', result_key: 'states_list', location_key: 'state_id', location_name_key: 'state_name' },
                { parent_field: 'state', child_field: 'state_zone', method: 'fetch_state_zone', result_key: 'state_zone_list', location_key: 'state_zone_id', location_name_key: 'state_zone_name' },
                { parent_field: 'state_zone', child_field: 'district', method: 'fetch_district', result_key: 'district_list', location_key: 'district_id', location_name_key: 'district_name' },
                { parent_field: 'district', child_field: 'district_zone', method: 'fetch_district_zone', result_key: 'district_zone_list', location_key: 'district_zone_id', location_name_key: 'district_zone_name' },
                { parent_field: 'district_zone', child_field: 'area', method: 'fetch_Area', result_key: 'area_list', location_key: 'area_id', location_name_key: 'area_name' },
                { parent_field: 'area', child_field: 'area_zone', method: 'fetch_AreaZone', result_key: 'area_zone_list', location_key: 'area_zone_id', location_name_key: 'area_zone_name' },
                { parent_field: 'area_zone', child_field: 'society', method: 'fetch_society', result_key: 'society_list', location_key: 'society_id', location_name_key: 'society_name' },
                { parent_field: 'society', child_field: 'sub_society', method: 'fetch_sub_society', result_key: 'sub_society_list', location_key: 'sub_society_code', location_name_key: 'sub_society_name' },
                { parent_field: 'sub_society', child_field: 'street', method: 'fetch_street', result_key: 'street', location_key: 'street_code', location_name_key: 'street_name' }
            ];
        
            let existing_locations = frm.doc.location_list.map(row => row.location_id);
        
            field_mapping.forEach(field => {
                if (frm.doc[field.parent_field] && !frm.doc[field.child_field]) {
                    frappe.call({
                        method: `padmavati_crm.padmavati_crm.doctype.area_allocation.area_allocation.${field.method}`,
                        args: {
                            doctype: frm.doc[field.parent_field],
                            name: frm.doc.country,
                            [field.child_field]: field.child_field
                        },
                        callback: function (response) {
                            if (response.message) {
                                console.log("lll",response.message);
                                response.message[field.result_key].forEach(zone => {
                                    if (!existing_locations.includes(zone[field.location_key])) {
                                        let new_row = frm.add_child('location_list');
                                        new_row.location_name = zone[field.location_name_key];
                                        new_row.location_id = zone[field.location_key];
                                        new_row.fieldname = field.child_field;
                                        existing_locations.push(zone[field.location_key]); // Ensure no duplicates
                                    }
                                });
        
                                frm.refresh_field('location_list');
                            }
                        }
                    });
                }
            });
        });
        

        
    },
    country: function (frm) {
        frm.set_query("country_zone", function () {
        //   console.log("asdkasdm;");
          return {
            filters: {
              country: frm.doc.country,
            },
          };
        });
      },
    
    country_zone(frm) {
        frm.set_query("state", function () {
            // console.log("asdkasdm;");
            return {
              filters: {
                country_zone: frm.doc.country_zone,
              },
            };
          });
        if (frm.doc.country_zone) {
            fetchRelatedData(frm, "country_zone", frm.doc.country_zone, "state", "get_related_data", "state_id")
                .then(state => {
                    // Set the state value silently
                    frm.silently(() => {
                        frm.set_value("state", state.state_id);
                    });
                    frm.refresh_field("state");
                    return fetchRelatedData(frm, "state", state.state_id, "state_zone", "state_doc", "state_zone_id");
                })
                .then(stateZone => {
                    // Set the state_zone value silently
                    frm.silently(() => {
                        frm.set_value("state_zone", stateZone.state_zone_id);
                    });
                    frm.refresh_field("state_zone");
                    return fetchRelatedData(frm, "state_zone", stateZone.state_zone_id, "district", "state_zone_doc", "district_id");
                })
                .then(district => fetchRelatedData(frm, "district", district.district_id, "district_zone", "dist", "district_zone_id"))
                .then(districtZone => fetchRelatedData(frm, "district_zone", districtZone.district_zone_id, "area", "dist_zone", "area_id"))
                .then(area => fetchRelatedData(frm, "area", area.area_id, "area_zone", "area_area", "area_zone_id"))
                .then(areaZone => fetchRelatedData(frm, "area_zone", areaZone.area_zone_id, "society", "area_area_zone", "society_id"))
                .then(society => fetchRelatedData(frm, "society", society.society_id, "sub_society", "society_so", "sub_society_id"))
                .then(subSociety => fetchRelatedData(frm, "sub_society", subSociety.sub_society_id, "street", "sub_society_so", "street_id"))
                .catch(err => {
                    console.error("Error fetching data:", err);
                });
        }
    },

    state(frm) {
        if (frm.doc.state) {
            frm.set_query("state_zone", function () {
                // console.log("asdkasdm;");
                return {
                  filters: {
                    state: frm.doc.state,
                  },
                };
              });
            fetchRelatedData(frm, "state", frm.doc.state, "state_zone", "state_doc", "state_zone_id")
                .then(stateZone => {
                    //console.log("Fetched State Zone:", stateZone);
                    if (stateZone) {
                        // Set state_zone value silently
                        frm.silently(() => {
                            frm.set_value("state_zone", stateZone.state_zone_id);
                        });
                        frm.refresh_field("state_zone");
                        return fetchRelatedData(frm, "state_zone", stateZone.state_zone_id, "district", "state_zone_doc", "district_id");
                    }
                })
                .then(district => {
                    //console.log("Fetched District:", district);
                    if (district) {
                        return fetchRelatedData(frm, "district", district.district_id, "district_zone", "dist", "district_zone_id");
                    }
                })
                .then(districtZone => {
                    //console.log("Fetched District Zone:", districtZone);
                    if (districtZone) {
                        return fetchRelatedData(frm, "district_zone", districtZone.district_zone_id, "area", "dist_zone", "area_id");
                    }
                })
                .then(area => {
                    //console.log("Fetched Area:", area);
                    if (area) {
                        return fetchRelatedData(frm, "area", area.area_id, "area_zone", "area_area", "area_zone_id");
                    }
                })
                .then(areaZone => {
                    //console.log("Fetched Area Zone:", areaZone);
                    if (areaZone) {
                        return fetchRelatedData(frm, "area_zone", areaZone.area_zone_id, "society", "area_area_zone", "society_id");
                    }
                })
                .then(society => {
                    //console.log("Fetched Society:", society);
                    if (society) {
                        return fetchRelatedData(frm, "society", society.society_id, "sub_society", "society_so", "sub_society_id");
                    }
                })
                .then(subSociety => {
                    //console.log("Fetched Sub Society:", subSociety);
                    if (subSociety) {
                        return fetchRelatedData(frm, "sub_society", subSociety.sub_society_id, "street", "sub_society_so", "street_id");
                    }
                })
                .catch(err => {
                    console.error("Error fetching data:", err);
                    // frappe.msgprint(__('There was an error fetching the related state data.'));
                });
        }
    },

    state_zone: async function(frm) {
        frm.set_query("district", function () {
            // console.log("asdkasdm;");
            return {
              filters: {
                state_zone: frm.doc.state_zone,
              },
            };
          });
        if (frm.doc.state_zone && !bypassStateLogic && !skipStateLogic) {
            try {
                const district = await fetchRelatedData(frm, "state_zone", frm.doc.state_zone, "district", "state_zone_doc", "district_id");
                //console.log("Fetched District:", district);

                if (district) {
                    const districtZone = await fetchRelatedData(frm, "district", district.district_id, "district_zone", "dist", "district_zone_id");
                    //console.log("Fetched District Zone:", districtZone);

                    if (districtZone) {
                        const area = await fetchRelatedData(frm, "district_zone", districtZone.district_zone_id, "area", "dist_zone", "area_id");
                        //console.log("Fetched Area:", area);

                        if (area) {
                            const areaZone = await fetchRelatedData(frm, "area", area.area_id, "area_zone", "area_area", "area_zone_id");
                            //console.log("Fetched Area Zone:", areaZone);

                            if (areaZone) {
                                const society = await fetchRelatedData(frm, "area_zone", areaZone.area_zone_id, "society", "area_area_zone", "society_id");
                                //console.log("Fetched Society:", society);

                                if (society) {
                                    const societyZone = await fetchRelatedData(frm, "society", society.society_id, "sub_society", "society_so", "sub_society_id");
                                    //console.log("Fetched Society Zone:", societyZone);
                                    if (societyZone) {
                                        const street = await fetchRelatedData(frm, "sub_society", societyZone.sub_society_id, "street", "sub_society_so", "street_id");
                                        //console.log("Fetched Street:", street);
                                    }
                                }
                            }
                        }
                    }
                }
            } catch (err) {
                console.error("Error fetching state data:", err);
                // frappe.msgprint(__('There was an error fetching the related state data.'));
            }
        } else {
            bypassStateLogic = false;
        }
    },
    district: async function(frm) {

        frm.set_query("district_zone", function () {
            // console.log("asdkasdm;");
            return {
              filters: {
                district: frm.doc.district,
              },
            };
          });
        if (frm.doc.district && !bypassStateLogic && !skipStateLogic) {
            try {
                const district_zone = await fetchRelatedData(frm, "district", frm.doc.district, "district_zone", "dist", "district_zone_id");
                //console.log("Fetched District:", district_zone);

                if (district_zone) {
                    
                    //console.log("Fetched District Zone:", district_zone);

                    if (district_zone) {
                        const area = await fetchRelatedData(frm, "district_zone", district_zone.district_zone_id, "area", "dist_zone", "area_id");
                        //console.log("Fetched Area:", area);

                        if (area) {
                            const areaZone = await fetchRelatedData(frm, "area", area.area_id, "area_zone", "area_area", "area_zone_id");
                            //console.log("Fetched Area Zone:", areaZone);

                            if (areaZone) {
                                const society = await fetchRelatedData(frm, "area_zone", areaZone.area_zone_id, "society", "area_area_zone", "society_id");
                                //console.log("Fetched Society:", society);

                                if (society) {
                                    const societyZone = await fetchRelatedData(frm, "society", society.society_id, "sub_society", "society_so", "sub_society_id");
                                    //console.log("Fetched Society Zone:", societyZone);
                                    if (societyZone) {
                                        const street = await fetchRelatedData(frm, "sub_society", societyZone.sub_society_id, "street", "sub_society_so", "street_id");
                                        //console.log("Fetched Street:", street);
                                    }
                                }
                            }
                        }
                    }
                }
            } catch (err) {
                console.error("Error fetching state data:", err);
                // frappe.msgprint(__('There was an error fetching the related state data.'));
            }
        } else {
            bypassStateLogic = false;
        }
    },
    district_zone: async function(frm) {

        frm.set_query("area", function () {
            // console.log("asdkasdm;");
            return {
              filters: {
                district_zone: frm.doc.district_zone,
              },
            };
          });
        if (frm.doc.district_zone && !bypassStateLogic && !skipStateLogic) {
            try {
                const area = await fetchRelatedData(frm, "district_zone", frm.doc.district_zone, "area", "dist_zone", "area_id");
                //console.log("Fetched District:", area);
                    if (area) {
                       
                        //console.log("Fetched Area:", area);

                        if (area) {
                            const areaZone = await fetchRelatedData(frm, "area", area.area_id, "area_zone", "area_area", "area_zone_id");
                            //console.log("Fetched Area Zone:", areaZone);

                            if (areaZone) {
                                const society = await fetchRelatedData(frm, "area_zone", areaZone.area_zone_id, "society", "area_area_zone", "society_id");
                                //console.log("Fetched Society:", society);

                                if (society) {
                                    const societyZone = await fetchRelatedData(frm, "society", society.society_id, "sub_society", "society_so", "sub_society_id");
                                    //console.log("Fetched Society Zone:", societyZone);
                                    if (societyZone) {
                                        const street = await fetchRelatedData(frm, "sub_society", societyZone.sub_society_id, "street", "sub_society_so", "street_id");
                                        //console.log("Fetched Street:", street);
                                    }
                                }
                            }
                        }
                    }
                
            } catch (err) {
                console.error("Error fetching state data:", err);
                // frappe.msgprint(__('There was an error fetching the related state data.'));
            }
        } else {
            bypassStateLogic = false;
        }
    },
    area: async function(frm) {
        frm.set_query("area_zone", function () {
            // console.log("asdkasdm;");
            return {
              filters: {
                area: frm.doc.area,
              },
            };
          });

        if (frm.doc.area && !bypassStateLogic && !skipStateLogic) {
            try {
                const areaZone = await fetchRelatedData(frm, "area", frm.doc.area, "area_zone", "area_area", "area_zone_id");
              
                        if (areaZone) {
                            // const areaZone = await fetchRelatedData(frm, "area", area.area_id, "area_zone", "area_area", "area_zone_id");
                            //console.log("Fetched Area Zone:", areaZone);

                            if (areaZone) {
                                const society = await fetchRelatedData(frm, "area_zone", areaZone.area_zone_id, "society", "area_area_zone", "society_id");
                                //console.log("Fetched Society:", society);

                                if (society) {
                                    const societyZone = await fetchRelatedData(frm, "society", society.society_id, "sub_society", "society_so", "sub_society_id");
                                    //console.log("Fetched Society Zone:", societyZone);
                                    if (societyZone) {
                                        const street = await fetchRelatedData(frm, "sub_society", societyZone.sub_society_id, "street", "sub_society_so", "street_id");
                                        //console.log("Fetched Street:", street);
                                    }
                                }
                            }
                        }
                    
                
            } catch (err) {
                console.error("Error fetching state data:", err);
                // frappe.msgprint(__('There was an error fetching the related state data.'));
            }
        } else {
            bypassStateLogic = false;
        }
    },
    area_zone: async function(frm) {
        frm.set_query("society", function () {
            // console.log("asdkasdm;");
            return {
              filters: {
                area_zone: frm.doc.area_zone,
              },
            };
          });
        if (frm.doc.area_zone && !bypassStateLogic && !skipStateLogic) {
            try {
                const society = await fetchRelatedData(frm, "area_zone", frm.doc.area_zone, "society", "area_area_zone", "society_id");
              
                        if (society) {
                            // const areaZone = await fetchRelatedData(frm, "area", area.area_id, "area_zone", "area_area", "area_zone_id");
                            //console.log("Fetched Area Zone:", society);

                            if (society) {
                                // const society = await fetchRelatedData(frm, "area_zone", areaZone.area_zone_id, "society", "area_area_zone", "society_id");
                                //console.log("Fetched Society:", society);

                                if (society) {
                                    const societyZone = await fetchRelatedData(frm, "society", society.society_id, "sub_society", "society_so", "sub_society_id");
                                    //console.log("Fetched Society Zone:", societyZone);
                                    if (societyZone) {
                                        const street = await fetchRelatedData(frm, "sub_society", societyZone.sub_society_id, "street", "sub_society_so", "street_id");
                                        //console.log("Fetched Street:", street);
                                    }
                                }
                            }
                        }
                    
                
            } catch (err) {
                console.error("Error fetching state data:", err);
                // frappe.msgprint(__('There was an error fetching the related state data.'));
            }
        } else {
            bypassStateLogic = false;
        }
    },

    society: async function(frm) {
        frm.set_query("society", function () {
            // console.log("asdkasdm;");
            return {
              filters: {
                society: frm.doc.society,
              },
            };
          });
        if (frm.doc.society && !bypassStateLogic && !skipStateLogic) {
            try {
                const sub_society = await fetchRelatedData(frm, "society", frm.doc.society, "sub_society", "society_so", "sub_society_id");
                                 if (sub_society) {
                                    // const societyZone = await fetchRelatedData(frm, "society", society.society_id, "sub_society", "society_so", "sub_society_id");
                                    //console.log("Fetched Society Zone:", sub_society);
                                    if (sub_society) {
                                        const street = await fetchRelatedData(frm, "sub_society", sub_society.sub_society_id, "street", "sub_society_so", "street_id");
                                        //console.log("Fetched Street:", street);
                                    }
                                }
                            
                    
                
            } catch (err) {
                console.error("Error fetching state data:", err);
                // frappe.msgprint(__('There was an error fetching the related state data.'));
            }
        } else {
            bypassStateLogic = false;
        }
    },
    sub_society: async function(frm) {
        frm.set_query("street", function () {
            // console.log("asdkasdm;");
            return {
              filters: {
                sub_society: frm.doc.sub_society,
              },
            };
          });
        if (frm.doc.sub_society && !bypassStateLogic && !skipStateLogic) {
            try {
                const sub_society = await fetchRelatedData(frm, "sub_society", frm.doc.sub_society, "street", "sub_society_so", "street_id");
                                 if (sub_society) {
                                    // const societyZone = await fetchRelatedData(frm, "society", society.society_id, "sub_society", "society_so", "sub_society_id");
                                    //console.log("street", sub_society);
                           
                                }
                                                              
            } catch (err) {
                console.error("Error fetching state data:", err);
                // frappe.msgprint(__('There was an error fetching the related state data.'));
            }
        } else {
            bypassStateLogic = false;
        }
    },
});

function fetchRelatedData(frm, sourceField, sourceValue, targetField, method, responseField) {
    return frm.call(method, { [sourceField]: sourceValue }).then(r => {
        let result = r.message;
        frm.set_value(targetField, result[responseField]);
        frm.refresh_field(targetField);
        return result;
    });
}

function refreshSalesPerson(frm) {
    frm.call("fetch_salesPerson").then((r) => {
        //console.log(r.message);
        frm.refresh_field("sales_person");
        frm.refresh_field("designation");
        
    });
}