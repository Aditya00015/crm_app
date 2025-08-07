frappe.ui.form.on('Target Breakdown', {
  ctc (frm) {
    if (frm.doc.ctc > 0) {
      let perMonthSalary = frm.doc.ctc / 12
      frm.set_value('per_month_salary', perMonthSalary)
    }
  },

  onload (frm) {
    frm.set_query('designation', function () {
      return {
        query: 'padmavati_crm.controllers.queries.customGroup_query',
        filters: {
          custom_is_salesperson: 1
        }
      }
    })
  },

  territory_type (frm) {
    if (frm.doc.territory_type) {
      frm.set_query('territory', function () {
        return {
          filters: {
            custom_territory_type: frm.doc.territory_type
          }
        }
      })
    }
  }
})

frappe.ui.form.on('Item Breakdown', {
  target_per_month (frm, cdt, cdn) {
    let child = locals[cdt][cdn]
    child.salary_per_month = Math.round(child.margin * child.target_per_month)
    frm.refresh_field('itemgroups')
  },
  margin (frm, cdt, cdn) {
    let child = locals[cdt][cdn]
    if (child.target_per_month) {
      child.salary_per_month = Math.round(child.margin * child.target_per_month)
      frm.refresh_field('itemgroups')
    }
  },
  itemgroups_add (frm, cdt, cdn) {
    let child = locals[cdt][cdn]
    if (frm.doc.target_based_on == 'Amount') {
      child.target_based_on = "Item Group"
      frm.refresh_field('itemgroups')
    } else {
      child.target_based_on = frm.doc.target_based_on
      frm.refresh_field('itemgroups')
    }
  }
})
