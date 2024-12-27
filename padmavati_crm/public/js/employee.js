frappe.ui.form.on("Employee", {
  ctc(frm) {
    if (frm.doc.ctc > 0.0) {
      frm.call("salesPersonOrderTarget");
    }
    if (frm.doc.ctc === null) {
      frm.set_value("custom_per_order_margin", 0);
      frm.refresh_field("custom_per_order_margin");
    }
  },
  designation(frm) {
    frm.call("fetchSundaysForSalesPerson");
  },
  refresh: function (frm) {
    var tabLinks = document.querySelectorAll(".nav-link");
    tabLinks.forEach((tabLink) => {
      tabLink.addEventListener("click", (e) => {
        const clickedText = e.target.textContent.trim();
        if (clickedText === "Salary") {
          if (!frm.doc.holiday_list) {
            frappe.throw("Fill in Holiday list!");
          }
        }
      });
    });
    frm.fields_dict.date_of_joining.datepicker.update({
			minDate: new Date(frappe.datetime.get_today()),
		});
    if (!frm.is_new()) {
      frm.add_custom_button(__('Assign Target'), function () {
          frappe.confirm(
              'Are you sure you want to proceed?',
              () => {
                  frm.call("updateEmployeeTarget");
              },
              () => {
                  frappe.show_alert('You didn\'t allocate the target', 5);
              }
          );
      }, __("Utilities"));
  
      frm.add_custom_button(__('Assign Credit Limit'), function () {
        frappe.call({
          method: "padmavati_crm.public.py.employee.create_credit_limit",
          args:{
            employee: frm.doc.name,
            credit_limit: frm.doc.ctc
          },
          callback: function (response) {
            if (response.message) {
              frappe.msgprint(__('Credit limit assigned successfully!'));
            }
          },
        });
      }, __("Utilities"));
  
      
  }
  
  },

});
