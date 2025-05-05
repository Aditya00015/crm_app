frappe.listview_settings["Employee"] = {
    onload: function(listview) {
        listview.page.add_action_item(__("Update Target"), () => {
            var selectedEmployees = listview.get_checked_items().map(data => data.name)
            selectedEmployees.forEach(data => {
                frappe.call({
                    method: "padmavati_crm.public.py.employee.employee_details",
                    args: {
                        employee_name: data
                    },
                })
            })
        })
    }
}