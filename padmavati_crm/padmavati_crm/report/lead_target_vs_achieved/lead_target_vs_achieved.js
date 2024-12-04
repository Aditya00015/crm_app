frappe.query_reports["Lead Target Vs Achieved"] = {
    "filters": [
        {
            fieldname: "sales_person",
            label: __("Sales Person"),
            fieldtype: "Link",
            options: "Sales Person",
        },
        {
            fieldname: "from_date",
            label: __("From Date"),
            fieldtype: "Date",
            default: frappe.datetime.get_today(),
            reqd: 0,
        },
        {
            fieldname: "to_date",
            label: __("To Date"),
            fieldtype: "Date",
            default: frappe.datetime.get_today(),
            reqd: 0,
        },
        {
            fieldname: "team_details",
            label: __("Team Members"),
            fieldtype: "Check",
            default: 1,
        },
    ],
    onload: function (report) {
        getSalesPersonName(frappe.session.user, function (sales_person_name) {
            if (sales_person_name) {
                frappe.query_report.set_filter_value('sales_person', sales_person_name);
            }
        });

        report.page.add_inner_button(__('Open Sales Order'), function() {
            let sales_person = report.get_filter_value('sales_person');
            let from_date = report.get_filter_value('from_date');
            let to_date = report.get_filter_value('to_date');

            console.log(sales_person, from_date, to_date);

            let formatted_from_date = formatDate(from_date);
            let formatted_to_date = formatDate(to_date);

            let date_range = `["Between", ["${formatted_from_date}", "${formatted_to_date}"]]`;
            let encoded_date_range = encodeURIComponent(date_range);
            let base_url = window.location.origin;
            let custom_sales_person = encodeURIComponent(sales_person);

            let url = `${base_url}/app/sales-order?transaction_date=${encoded_date_range}&custom_sales_person=${custom_sales_person}`;
            console.log(url);

            window.location.href = url;
        });
    },
};

function getSalesPersonName(SalesPersonEmailId, callback) {
    frappe.call({
        method: "silverblue_otp.utils.commonAPIs.logged_in_sales_person_details",
        args: {
            "sales_person_id": SalesPersonEmailId
        },
        callback: function (r) {
            if (r.message) {
                callback(r.message.sales_person);
            } else {
                callback(null);
            }
        }
    });
}

// Function to format date from yyyy-mm-dd to dd-mm-yyyy
function formatDate(date) {
    let dateObj = new Date(date);
    let day = String(dateObj.getDate()).padStart(2, '0');
    let month = String(dateObj.getMonth() + 1).padStart(2, '0'); // Months are 0-indexed
    let year = dateObj.getFullYear();
    return `${year}-${month}-${day}`; // Returns in yyyy-mm-dd format
}
