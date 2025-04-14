frappe.ui.form.on('Sales Person', {
    refresh: function (frm) {
        frm.fields_dict['custom_location_list'].grid.wrapper.find('.grid-add-row').hide();
    }
});
