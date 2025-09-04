frappe.ui.form.on("LMS Quiz", {
    custom_use_for: function (frm) {
        // By default, hide the field
        frm.set_df_property("custom_reference_type", "hidden", 0);
        frm.set_df_property("custom_reference_group", "hidden", 0);


        if (frm.doc.custom_use_for === "Kyc verification") {
            frm.set_value("custom_reference_type", null);
            frm.set_df_property("custom_reference_type", "reqd", 1);
            frm.set_df_property("custom_reference_group", "reqd", 1);
            frm.set_df_property("custom_reference_type", "read_only", 0);



        } else if (frm.doc.custom_use_for === "Lead") {
            frm.set_value("custom_reference_type", "Customer Group");
            frm.set_df_property("custom_reference_type", "hidden", 0);
            frm.set_df_property("custom_reference_type", "read_only", 1);

            frm.set_df_property("custom_reference_type", "reqd", 1);
            frm.set_df_property("custom_reference_group", "reqd", 1);


        } else if (frm.doc.custom_use_for === "Opportunity") {
            frm.set_value("custom_reference_type", "Customer Group");
            frm.set_df_property("custom_reference_type", "hidden", 0);
            frm.set_df_property("custom_reference_type", "read_only", 1);
            frm.set_df_property("custom_reference_type", "reqd", 1);
            frm.set_df_property("custom_reference_group", "reqd", 1);


        } else if (frm.doc.custom_use_for === "Survey Form") {
            frm.set_df_property("custom_reference_type", "hidden", 1);
            frm.set_df_property("custom_reference_group", "hidden", 1);

        }
    },

    refresh: function (frm) {
        // Run once on refresh also, to apply the correct visibility
        frm.trigger("custom_use_for");
    }
});
