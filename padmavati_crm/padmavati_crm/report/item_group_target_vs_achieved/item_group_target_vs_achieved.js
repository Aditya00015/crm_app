frappe.query_reports["Item Group Target Vs Achieved"] = {
	"filters": [
		{
			"fieldname": "date",
			"label": __("Date"),
			"fieldtype": "Select",
			"options": "Today\nThis Week\nThis Month\nThis Quarter\nThis Year",
			"default": "Today",
			"reqd": 1
		},
		{
			"fieldname": "sales_person",
			"label": __("Sales Person"),
			"fieldtype": "Link",
			"options": "Sales Person",
			"default": "",
			"reqd": 0
		},
		// {
        //     "fieldname": "from_date",
        //     "label": __("From"),
        //     "fieldtype": "Date",
        //     "depends_on": "eval:doc.date == 'Custom'"  
        // },
        // {
        //     "fieldname": "to_date",
        //     "label": __("To"),
        //     "fieldtype": "Date",
        //     "depends_on": "eval:doc.date == 'Custom'"  
        // },
        {
            "fieldname": "item_group",
            "label": __("Item Group"),
            "fieldtype": "Link",
            "options": "Item Group",
        },
        {
            "fieldname": "brand",
            "label": __("Brand"),
            "fieldtype": "Link",
            "options": "Brand",
        },
        // {
		// 	"fieldname": "location_type",
		// 	"label": __("Area Allocated"),
		// 	"fieldtype": "Select",
		// 	"options": "Country Zone\nStates\nState Zone\nDistricts\nDistrict Zone\nArea\nArea Zone\nSociety\nSub Society",
		// 	"default": "Today",
		// 	"reqd": 1
		// },
        
	]
};

