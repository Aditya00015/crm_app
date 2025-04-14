// Copyright (c) 2025, Sanskar and contributors
// For license information, please see license.txt

frappe.ui.form.on("KYC Verification", {
  reference_type: function(frm) {
    frm.set_value({
      "reference_name": "",
      "name1": "",
      "contact_no": "",
      "group": "",
      "address": "",
      
  });

},
  reference_name: function(frm) {
   
    const referenceMappings = {
        "Customer": "customer_name",
        "Supplier": "supplier_name",
        "Employee": "employee_name",
        "Sales Partner": "partner_name",
        
    };

    const fieldName = referenceMappings[frm.doc.reference_type];
    

    if (fieldName && frm.doc.reference_name) {
        frappe.db.get_value(frm.doc.reference_type, frm.doc.reference_name, fieldName, function(value) {
            if (value) {
                console.log(value[fieldName]);
                frm.set_value("name1", value[fieldName]);
                frm.call('contact_number').then((r) => {
                  if (r.message) {
                      frm.set_value('contact_no', r.message); 
                  } 
                  frm.call('get_UserGroup').then((r)=>{
                    if(r.message){
                        frm.set_value('group', r.message); 
                    }
                  
                  frm.call('get_address').then((r) => {
                    if (r.message) {
                        let address = `${r.message.address_line1 || ''}\n${r.message.address_line2 || ''}\n${r.message.city || ''}, ${r.message.state || ''} - ${r.message.pincode || ''}\n${r.message.country || ''}`;
                        frm.set_value('address', address); 
                        console.log("Formatted Address:", address);
                    }
                });
              })
              });
                // frm.call('get_UserGroup').then((r)=>{
                //   if(r.message){
                //       console.log("User Group:", r.message);
                //       frm.set_value('group', r.message); 
                //   }
                // })
            }
        });
    }
},

});
