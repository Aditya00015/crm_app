frappe.ui.form.on("Employee", {
  setup(frm) {
    toggleTargetFields(frm)
  },
  ctc(frm) {
    if (frm.doc.ctc > 0.0) {
      frm.call("fetchSundaysForSalesPerson").then(r => {
        if (r.message === "Template Assign") {
          frm.set_query("custom_target_template", {
            filters: {
              ctc: ["=", frm.doc.ctc],
              enabled: 1
            }
          })
        }
        else {
          frm.call("salesPersonOrderTarget");
        }
      })
    }
    if (frm.doc.ctc === null) {
      frm.set_value("custom_per_order_margin", 0);
      frm.refresh_field("custom_per_order_margin");
    }
  },
  designation(frm) {
    toggleTargetFields(frm)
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
      if (!frm.doc.custom_target_template) {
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
      }
      if (frm.doc.custom_target_template) {
        frm.add_custom_button(__('Update Target'), function () {
          frappe.confirm(
            'Are you sure you want to proceed?',
            () => {
              frm.call("updateTemplatetarget");
            },
            () => {
              frappe.show_alert('You didn\'t allocate the target', 5);
            }
          );
        }, __("Utilities"));
      }
      // frm.add_custom_button(__('Assign Credit Limit'), function () {
      //   frappe.call({
      //     method: "padmavati_crm.public.py.employee.create_credit_limit",
      //     args: {
      //       employee: frm.doc.name,
      //       credit_limit: frm.doc.ctc
      //     },
      //     callback: function (response) {
      //       if (response.message) {
      //         frappe.msgprint(__('Credit limit assigned successfully!'));
      //       }
      //     },
      //   });
      // }, __("Utilities"));
    }
  },
  custom_target_template(frm) {
    if (frm.doc.custom_target_template.length > 0) {
      frm.call("targetTemplatePreview").then(r => {
        frm.set_df_property('custom_template_preview', 'hidden', 0)
        frm.set_df_property('custom_template_preview', 'options', r.message)
      }
      )
    } else {
      frm.set_df_property('custom_template_preview', 'hidden', 1);
    }
  }
});


// Function to toggle the target fields
function toggleTargetFields(frm) {
  frm.call("fetchSundaysForSalesPerson").then(r => {
    if (r.message === "Template Assign") {
      frm.set_df_property("custom_section_break_dkje2", "hidden", 1);
      frm.set_df_property("custom_section_break_1vabx", "hidden", 0);
    }
    else {
      frm.set_df_property("custom_section_break_dkje2", "hidden", 0);
      frm.set_df_property("custom_section_break_1vabx", "hidden", 1);
    }
  });
}