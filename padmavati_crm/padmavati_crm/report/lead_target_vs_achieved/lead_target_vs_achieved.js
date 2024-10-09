frappe.query_reports["Lead Target Vs Achieved"] = {
    "filters": [
        {
            "fieldname": "date",
            "label": __("Date"),
            "fieldtype": "Select",
            "options": "Daily\nThis Week\nThis Month\nThis Quarter\nThis Year",
            "default": "Daily",
            "reqd": 1
        },
        {
            "fieldname": "sales_person",
            "label": __("Sales Person"),
            "fieldtype": "Link",
            "options": "Sales Person",
            "default": "",
            "reqd": 0
        }
    ],
    // onload: function(report) {
    //     let user_email = frappe.session.user;

    //     // Step 1: Get the employee associated with the user
    //     frappe.db.get_value('Employee', { 'user_id': user_email }, ['name'])
    //         .then(response => {
    //             let employee = response.message;

    //             if (!employee) {    
    //                 frappe.throw("No employee found for the logged-in user.");
    //                 return;
    //             }

    //             // Step 2: Get the sales person associated with the employee
    //             return frappe.db.get_value('Sales Person', { 'employee': employee.name }, 'sales_person_name');
    //         })
    //         .then(response => {
    //             let sales_person = response.message;

    //             if (!sales_person) {
    //                 frappe.throw("No sales person found for the employee.");
    //                 return;
    //             }

    //             // Step 3: Set the default value for the sales_person filter
    //             report.set_filter_value("sales_person", sales_person.sales_person_name);
    //         })
    //         .catch(err => {
    //             console.error(err);
    //         });
    // }
};
