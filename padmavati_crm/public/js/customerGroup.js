frappe.ui.form.on('Template Assignees', {
  custom_sales_person_designation_add: function (frm, cdt, cdn) {
    let row = locals[cdt][cdn]
    frm.fields_dict['custom_sales_person_designation'].grid.get_field(
      'designation'
    ).get_query = function () {
      return {
        filters: [['Designation', 'custom_is_salesperson', '=', 1]]
      }
    }
  }
})
