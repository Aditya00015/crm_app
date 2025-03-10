
frappe.ui.form.on('Customer', {

    refresh: function (frm) {
        frm.add_custom_button(__("KYC Request"), function () {
            frappe.model.open_mapped_doc({
                method: "padmavati_crm.padmavati_crm.doctype.kyc_verification.kyc_verification.kyc_verification_request",
                frm: frm
            })
        }, __("Actions"))
    },
}
)


