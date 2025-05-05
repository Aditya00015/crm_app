// Mapping from subdivision abbreviation to full state names
const subdivisionMap = {
    "AN": "Andaman and Nicobar Islands",
    "AP": "Andhra Pradesh",
    "AR": "Arunachal Pradesh",
    "AS": "Assam",
    "BR": "Bihar",
    "CG": "Chhattisgarh",
    "CH": "Chandigarh",
    "DH": "Dadra and Nagar Haveli and Daman and Diu",
    "DL": "Delhi",
    "GA": "Goa",
    "GJ": "Gujarat",
    "HP": "Himachal Pradesh",
    "HR": "Haryana",
    "JH": "Jharkhand",
    "JK": "Jammu and Kashmir",
    "KA": "Karnataka",
    "KL": "Kerala",
    "LA": "Ladakh",
    "LD": "Lakshadweep",
    "MH": "Maharashtra",
    "ML": "Meghalaya",
    "MN": "Manipur",
    "MP": "Madhya Pradesh",
    "MZ": "Mizoram",
    "NL": "Nagaland",
    "OD": "Odisha",
    "PB": "Punjab",
    "PY": "Puducherry",
    "RJ": "Rajasthan",
    "SK": "Sikkim",
    "TN": "Tamil Nadu",
    "TR": "Tripura",
    "TS": "Telangana",
    "UK": "Uttarakhand",
    "UP": "Uttar Pradesh",
    "WB": "West Bengal"
};

frappe.ui.form.on("Holiday List", {
    subdivision(frm) {
        if (frm.doc.subdivision.length > 0) {
            // Get the subdivision abbreviation
            let subdivisionCode = frm.doc.subdivision;

            // Convert to full state name using the map
            let fullStateName = subdivisionMap[subdivisionCode] || "";

            if (fullStateName) {
                // Use the full state name in the frappe call filter
                frappe.call({
                    method: "frappe.client.get_list",
                    args: {
                        doctype: "States",
                        filters: {
                            state_name: fullStateName, // Use the full state name here
                        },
                        fields: ["*"]
                    },
                    callback: (r) => {
                        let response = r.message[0].name;
                        frm.set_value("custom_geographic_state", response);
                        frm.refresh_field("custom_geographic_state");
                    }
                });
            }
        }
    }
});
