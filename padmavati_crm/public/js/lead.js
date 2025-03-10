// Custom JS file for Lead Doctype
frappe.ui.form.on('Lead', {
  onload (frm) {
    let user_email = frappe.session.user_email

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
            frm.set_query('custom_lead_group', function () {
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

  refresh (frm) {
    // Setting button based on the qualification status(In Process)
    if (frm.doc.qualification_status === 'In Process') {
      frm.add_custom_button(
        __('Create Customer', function () {
        })
      )
    }
  },
  // Fetching the child table from the customer group child table based on the Customer Lead Group
  custom_lead_group (frm) {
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
