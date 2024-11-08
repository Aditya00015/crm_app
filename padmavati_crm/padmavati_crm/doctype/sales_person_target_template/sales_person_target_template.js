// Copyright (c) 2024, Sanskar and contributors
// For license information, please see license.txt

let debounceTimeout;
frappe.ui.form.on("Sales Person Target Template", {
  setup(frm) {
    frappe.db
      .get_single_value("Target Settings", "sales_target_grace_period_days")
      .then((r) => frm.set_value("performance_grace_period", r))
      .catch((error) => console.error("Error fetching value:", error));
    update_description_property(frm);
  },
  refresh(frm) {
    frm.fields_dict.from_date.datepicker.update({
      minDate: new Date(frappe.datetime.get_today()),
    });
    frm.fields_dict.to_date.datepicker.update({
      minDate: new Date(frappe.datetime.get_today()),
    });
  },
  include_sundays(frm) {
    if (frm.doc.to_date.length > 0) {
      frm.call("get_the_total_days_of_distribution").then((r) => {
        frm.set_value("total_days", r.message.length);
        frm.refresh_field("total_days");
      });
    }
    update_description_property(frm);
  },
  consider_holiday_list(frm) {
    if (
      frm.doc.state &&
      frm.doc.state.length > 0 &&
      frm.doc.consider_holiday_list === 1
    ) {
      frappe.db.get_value(
        "Holiday List",
        { custom_geographic_state: frm.doc.state },
        "name",
        (value) => {
          if (value.name) {
            frm.set_value("holiday_list", value.name);
            frm.refresh_field("holiday_list");
            if (debounceTimeout) {
              clearTimeout(debounceTimeout);
            }

            debounceTimeout = setTimeout(() => {
              frm.call("get_the_total_days_of_distribution").then((r) => {
                frm.set_value("total_days", r.message.length);
                frm.refresh_field("total_days");
              });
            }, 300);
          } else {
            frm.set_value("holiday_list", "");
            frm.refresh_field("holiday_list");
            if (debounceTimeout) {
              clearTimeout(debounceTimeout);
            }

            debounceTimeout = setTimeout(() => {
              frm.call("get_the_total_days_of_distribution").then((r) => {
                frm.set_value("total_days", r.message.length);
                frm.refresh_field("total_days");
              });
            }, 300);
          }
        }
      );
    } else {
      frm.set_value("holiday_list", "");
      frm.refresh_field("holiday_list");
      if (debounceTimeout) {
        clearTimeout(debounceTimeout);
      }

      debounceTimeout = setTimeout(() => {
        frm.call("get_the_total_days_of_distribution").then((r) => {
          frm.set_value("total_days", r.message.length);
          frm.refresh_field("total_days");
        });
      }, 300);
    }
    update_description_property(frm);
  },
  item_group_wise(frm) {
    if (frm.doc.item_code_wise === 1 && frm.doc.item_group_wise === 1) {
      frm.set_value("item_group_wise", 1);
      frm.set_value("item_code_wise", 0);
      frm.set_value("item_distribution", []);
      frm.refresh_field("item_distribution");
    }
  },
  item_code_wise(frm) {
    if (frm.doc.item_group_wise === 1 && frm.doc.item_code_wise === 1) {
      frm.set_value("item_code_wise", 1);
      frm.set_value("item_group_wise", 0);
      frm.set_value("item_group_distribution", []);
      frm.refresh_field("item_group_distribution");
    }
  },
  to_date(frm) {
    frm.call("get_the_total_days_of_distribution").then((r) => {
      frm.set_value("total_days", r.message.length);
      frm.refresh_field("total_days");
    });
  },
  template_category: function (frm) {
    frappe.db
      .get_single_value("Target Settings", "annual_auto_repeat_template")
      .then((auto_repeat_template) => {
        if (auto_repeat_template === frm.doc.template_category) {
          frm.call("get_fiscal_year").then((r) => {
            if (r) {
              frm.set_df_property("from_date", "read_only", 1);
              frm.set_df_property("to_date", "read_only", 1);
              frm.call("get_the_total_days_of_distribution").then((r) => {
                frm.set_value("total_days", r.message.length);
                frm.refresh_field("total_days");
              });
            }
          });
        } else {
          frm.set_df_property("from_date", "read_only", 0);
          frm.set_df_property("to_date", "read_only", 0);
        }
      })
      .catch((error) => {
        console.error("Error fetching template:", error);
      });
  },
});

// Set query for designation filter
frappe.ui.form.on("Sales Person Target Template", {
  onload(frm) {
    frm.set_query("designation", () => {
      return {
        filters: {
          custom_is_salesperson: 1,
        },
      };
    });
  },
});

//  ***************************************************************************************************************************** //
// *****************************************************Helper Functions************************************************ //
function update_description_property(frm) {
  if (frm.doc.include_sundays === 1 && frm.doc.consider_holiday_list === 0) {
    frm.set_df_property(
      "total_days",
      "description",
      "Including Sundays, didn`t consider Holidays"
    );
    frm.refresh_field("total_days");
  } else if (
    frm.doc.include_sundays === 1 &&
    frm.doc.consider_holiday_list === 1
  ) {
    frm.set_df_property(
      "total_days",
      "description",
      "Including Sundays and considered Holidays"
    );
    frm.refresh_field("total_days");
  } else if (
    frm.doc.include_sundays === 0 &&
    frm.doc.consider_holiday_list === 1
  ) {
    frm.set_df_property(
      "total_days",
      "description",
      "Excluding Sundays, considered Holidays"
    );
    frm.refresh_field("total_days");
  } else if (
    frm.doc.include_sundays === 0 &&
    frm.doc.consider_holiday_list === 0
  ) {
    frm.set_df_property(
      "total_days",
      "description",
      "Excluding Sundays, Holidays aren`t considered."
    );
    frm.refresh_field("total_days");
  }
}

//  ***************************************************************************************************************************** //
// *****************************************************Child Table Filters Logic*********************************************** //
frappe.ui.form.on("Target Distribution Table", {
  item_group_distribution_add: function (frm, cdt, cdn) {
    let row = locals[cdt][cdn];
    frm.fields_dict["item_group_distribution"].grid.get_field(
      "item_group"
    ).get_query = function () {
      return {
        filters: [["Item Group", "custom_brand", "=", row.brand]],
      };
    };
    frm.fields_dict["item_group_distribution"].grid.get_field("uom").get_query =
      function () {
        return {
          filters: [["UOM", "name", "in", ["Box"]]],
        };
      };
  },
  quantity_per_day: function (frm, cdt, cdn) {
    let row = locals[cdt][cdn];
    row.quantity = frm.doc.total_days * row.quantity_per_day;
    frm.refresh_field("item_group_distribution");
  },
});

frappe.ui.form.on("Item Code Distribution", {
  item_distribution_add: function (frm, cdt, cdn) {
    let row = locals[cdt][cdn];
    frm.fields_dict["item_distribution"].grid.get_field("item_name").get_query =
      function () {
        return {
          filters: [["Item", "brand", "=", row.brand]],
        };
      };
    frm.fields_dict["item_distribution"].grid.get_field("uom").get_query =
      function () {
        return {
          filters: [["UOM", "name", "in", ["Box"]]],
        };
      };
  },
  quantity: function (frm, cdt, cdn) {
    let row = locals[cdt][cdn];
    row.final_quantity_target = frm.doc.total_days * row.quantity;
    frm.refresh_field("item_distribution");
  },
});

frappe.ui.form.on("Lead Distribution", {
  per_day_target: function (frm, cdt, cdn) {
    let row = locals[cdt][cdn];
    row.target = frm.doc.total_days * row.per_day_target;
    frm.refresh_field("lead_allocation");
  },
});

frappe.ui.form.on("Visit Distribution", {
  per_day_target: function (frm, cdt, cdn) {
    let row = locals[cdt][cdn];
    row.final_target = frm.doc.total_days * row.per_day_target;
    frm.refresh_field("visit_allocation");
  },
});
