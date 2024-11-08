frappe.ui.form.on("Employee", {
  designation(frm) {
    frm.set_query("custom_target_template", function () {
      let filters = [
        [
          "Sales Person Target Template",
          "designation",
          "=",
          frm.doc.designation,
        ],
        ["Sales Person Target Template", "enabled", "=", 1],
      ];

      if (frm.doc.custom_country) {
        filters.push([
          "Sales Person Target Template",
          "country",
          "=",
          frm.doc.custom_country,
        ]);
      }

      if (frm.doc.custom_state_) {
        filters.push([
          "Sales Person Target Template",
          "state",
          "=",
          frm.doc.custom_state_,
        ]);
      }

      if (frm.doc.custom_district) {
        filters.push([
          "Sales Person Target Template",
          "district",
          "=",
          frm.doc.custom_district,
        ]);
      }

      if (frm.doc.custom_area) {
        filters.push([
          "Sales Person Target Template",
          "area",
          "=",
          frm.doc.custom_area,
        ]);
      }

      return {
        filters: filters,
      };
    });
  },
});
