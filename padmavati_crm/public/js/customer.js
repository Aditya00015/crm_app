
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
            if (frappe.session.logged_in_user !== 'Administrator') {
              // Fetch employee details based on user_email
              frappe.db
                .get_value('Employee', { user_id: user_email }, [
                  'name',
                  'employee_name'
                ])
                .then(response => {
                  let employee = response.message
      
                  if (!employee) {
                    frappe.throw('No employee found for the logged-in user.')
                    return
                  }
      
                  // Fetch sales person details based on employee
                  return frappe.db.get_value(
                    'Sales Person',
                    { employee: employee.name },
                    ['name', 'custom_employee_designation']
                  )
                })
                .then(response => {
                  let sales_person = response.message
      
                  if (!sales_person) {
                    frappe.throw('No sales person found for the employee.')
                    return
                  }
      
                  // Set custom sales person field value
                  frm.set_value('custom_sales_person', sales_person.name)
                  frm.refresh_field('custom_sales_person')
      
                  // Set query for custom_lead_group based on the sales person's designation
                  frm.set_query('customer_group', function () {
                    return {
                      query: 'padmavati_crm.controllers.queries.lead_query',
                      filters: {
                        custom_is_lead_group: 1,
                        salesPersonDesignation: sales_person.custom_employee_designation
                      }
                    }
                  })
                })
                .catch(err => {
                  console.error(err)
                })
            } else {
              // If the logged-in user is Administrator, set default value for custom_sales_person
              frm.set_value('custom_sales_person', 'Sales Team')
              frm.refresh_field('custom_sales_person')
            }
          }
    },

    
}
)

