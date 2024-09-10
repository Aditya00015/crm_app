const today = new Date().toISOString().split('T')[0];
var Sales_Person_Target_Response_Records;
var Sales_Person_Quantity_Records;
var Sales_Person_Lead_Records;
var Todays_Quantity_Record = [];
var Todays_Item_Target = [];
var This_weeks_Item_Target = [];
var This_months_Item_Target = [];
var This_years_Item_Target = [];
var Todays_Lead_Target = [];
var This_weeks_Lead_Target = [];
var This_months_Lead_Target = [];
var This_years_Lead_Target = [];
var Lead_Records;
var Todays_Lead_Record;
var This_weeks_Lead_record;
var This_months_Lead_record;
var This_quarters_Lead_record;
var This_Years_Lead_Record;
var This_Quarters_Lead_Value;
var Sales_Orders_Records;
var Current_Quarter;
var Final_Card_Quantity;


// ------------------------------------Function to get current quarter---------------------------------//
function getCurrentQuarter() {
	const today = new Date();
	const month = today.getMonth() + 1; // Months are zero-based, so add 1

	// Define the quarters and their corresponding months
	const quarters = [
		{ quarter: "Q1", months: [1, 2, 3] },
		{ quarter: "Q2", months: [4, 5, 6] },
		{ quarter: "Q3", months: [7, 8, 9] },
		{ quarter: "Q4", months: [10, 11, 12] }
	];

	// Find the quarter based on the month
	for (const q of quarters) {
		if (q.months.includes(month)) {
			return q.quarter;
		}
	}

	// Fallback (shouldn't happen if month is valid)
	return "Unknown Quarter";
}
// ------------------------------------Get the current quarter------------------------------------//
Current_Quarter = getCurrentQuarter();

// ------------------------------------Calculate quarterly lead target------------------------------------//
function calculateQuarterlyLead(data) {
	// Define the quarters and their corresponding months
	const quarters = {
		"Q1": [1, 2, 3],
		"Q2": [4, 5, 6],
		"Q3": [7, 8, 9],
		"Q4": [10, 11, 12]
	};

	// Initialize the totals object
	const totalsByQuarter = {
		"Q1": new Set(),
		"Q2": new Set(),
		"Q3": new Set(),
		"Q4": new Set()
	};

	// Function to determine the quarter based on the month
	function getQuarter(month) {
		for (const [quarter, months] of Object.entries(quarters)) {
			if (months.includes(month)) {
				return quarter;
			}
		}
		return null;
	}

	data.forEach(entry => {
		const monthlyTarget = parseInt(entry.monthly_lead_target, 10);
		const month = parseInt(entry.week_start.split("-")[1], 10); // Extract month from week_start
		const quarter = getQuarter(month);

		if (quarter) {
			// Add unique monthly targets to the Set for the corresponding quarter
			totalsByQuarter[quarter].add(monthlyTarget);
		}
	});

	// Convert totalsByQuarter Sets to their sums
	const result = Object.keys(totalsByQuarter).map(quarter => ({
		quarter: quarter,
		total: Array.from(totalsByQuarter[quarter]).reduce((acc, curr) => acc + curr, 0)
	}));

	// Filter result to get only the current quarter
	const currentQuarterResult = result.find(r => r.quarter === Current_Quarter);

	return currentQuarterResult || { quarter: Current_Quarter, total: 0 };
}

// ------------------------------------Function to calculate the yearly target for each item group------------------------------------//
function calculateYearlyTargetByGroup(data) {
	const totalsByGroup = {};

	data.forEach(entry => {
		const monthlyTarget = parseInt(entry.monthly_quantity_target, 10);

		if (!totalsByGroup[entry.item_group]) {
			totalsByGroup[entry.item_group] = {
				targets: new Set(),
				uom: entry.uom
			};
		}

		totalsByGroup[entry.item_group].targets.add(monthlyTarget);
	});

	const result = Object.keys(totalsByGroup).map(itemGroup => ({
		item_group: itemGroup,
		yearly_amount: Array.from(totalsByGroup[itemGroup].targets).reduce((sum, target) => sum + target, 0),
		uom: totalsByGroup[itemGroup].uom
	}));

	return result;
}

// ------------------------------------Function to calculate the yearly target for lead------------------------------------//
function calculateYearlyLead(data) {
	// Create an object to store unique monthly lead targets by group
	const totalsByGroup = {};

	data.forEach(entry => {
		const monthlyTarget = parseInt(entry.monthly_lead_target, 10);

		// Initialize the item group in the object if it does not exist
		if (!totalsByGroup[entry.parent]) {
			totalsByGroup[entry.parent] = {
				targets: new Set()
			};
		}

		// Add the monthly target to the set for the item group
		totalsByGroup[entry.parent].targets.add(monthlyTarget);
	});

	// Convert the set to a total sum for each item group
	const result = Object.keys(totalsByGroup).map(itemGroup => ({
		item_group: itemGroup,
		yearly_amount: Array.from(totalsByGroup[itemGroup].targets).reduce((sum, target) => sum + target, 0)
	}));

	return result;
}


// -----------------------------------Calling the fetch lead records function-------------------------------//
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_leads_records_based_on_sales_person",
	callback: (response) => {
		Lead_Records = response.message;
	}
})

// -----------------------------------Calling the fetch sales order records function-------------------------------//
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_sales_order_records_based_on_sales_person",
	callback: (response) => {
		Sales_Orders_Records = response.message;
	}
})

// --------------------------------Function to append lead_records in table------------------------------//
function appendLeadRecordsToTable() {
	const leadTableBody = document.getElementById('lead-report-data');

	Lead_Records.forEach(lead => {
		const row = document.createElement('tr');
		row.innerHTML = `
	        <td><a href="/app/lead/${lead.name}">${lead.name}</a></td>
	        <td>${lead.lead_name}</td>
	        <td>${lead.company_name}</td>
	        <td>${lead.industry}</td>
	        <td>${lead.mobile_no}</td>
	        <td>${lead.qualification_status}</td>
	    `;
		leadTableBody.appendChild(row);
	});
}


// --------------------------------Function to append sales_order_records in table------------------------------//
function appendSalesOrderRecordsToTable() {
	const salesOrderTableBody = document.getElementById('sales-order-report-data');

	Sales_Orders_Records.forEach(so => {
		const final_litre_quantities = [];
		so.items.forEach(item => {
			frappe.call({
				method: "frappe.client.get",
				args: {
					doctype: "Item",
					name: item.item_name,
				},
				callback: (response) => {
					const uom_table = response.message.uoms;
					const uom_conversion_factor = parseInt(uom_table.filter(data => data.uom === item.uom).map(data => data.conversion_factor));
					const litre_conversion_factor = parseInt(uom_table.filter(data => data.uom === "Litre").map(data => data.conversion_factor));
					final_litre_quantity = (uom_conversion_factor / litre_conversion_factor) * item.qty;
					final_litre_quantities.push({
						final_litre_quantity: final_litre_quantity,
						item_group: item.item_group
					});
					const row = document.createElement('tr');
					row.innerHTML = `
					<td><a href="/app/sales-order/${so.name}">${so.name}</a></td>
					<td>${so.customer}</td>
					<td>${item.item_name}</td>
					<td>${item.delivery_date}</td>
					<td>${item.uom}</td>
					<td>${item.qty}</td>
					<td>${final_litre_quantity}</td>
					`;
					salesOrderTableBody.appendChild(row);
					Final_Card_Quantity = final_litre_quantities;
				}
			})
		})
	});
}
// ----------------------------Calling the fetch todays lead record count------------------------------//
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_daily_lead_records_count",
	callback: (response) => {
		Todays_Lead_Record_Count = response.message;
	}
})

// -----------------------------------Calling the fetch this weeks lead record count--------------------//
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_this_weeks_lead_records_count",
	callback: (response) => {
		This_weeks_Lead_record = response.message;
	}
})

// -------------------------------Calling the fetch this months lead record count---------------------------//
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_this_months_lead_records_count",
	callback: (response) => {
		This_months_Lead_record = response.message;
	}
})

// ----------------------Calling the fetch this quarters lead records--------------------------------//
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_this_quarters_lead_records_count",
	callback: (response) => {
		This_quarters_Lead_record = response.message;
	}
})

// ---------------------Calling the fetch this years lead records-------------------------------//
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_this_years_lead_records_count",
	callback: (response) => {
		This_Years_Lead_Record = response.message;
	}
})

// *********************************Function to append the target********************************//
function appendTodaysTarget() {
	const todaytargetDiv = document.querySelector('.today_target');
	const weektargetDiv = document.querySelector('.weekly_target');
	const monthtargetDiv = document.querySelector('.monthly_target');
	const quartertargetDiv = document.querySelector('.quarterly_target');
	const yeartargetDiv = document.querySelector('.yearly_target');
	setTimeout(() => {
		const final_quantity_per_black_water = Final_Card_Quantity.filter(data => data.item_group === "Black Water").map(data => data.final_litre_quantity);
		Todays_Item_Target.forEach(item => {
			const itemDiv = document.createElement('div');
			itemDiv.classList.add('target-item');
			if (item.item_group === "Black Water") {
				itemDiv.innerHTML = `<h5>${item.item_group}: ${eval(final_quantity_per_black_water.join("+"))} /${item.item_group_target} ${item.item_group_uom}</h5>`;
			} else  {
				itemDiv.innerHTML = `<h5>${item.item_group}: 0 /${item.item_group_target} ${item.item_group_uom}</h5>`;
			}
			todaytargetDiv.appendChild(itemDiv);
		});
		// Append item and lead targets for today
		Todays_Lead_Target.forEach(lead => {
			const leadDiv = document.createElement('div');
			leadDiv.classList.add('target-lead');
			leadDiv.innerHTML = `<h5>Leads: ${Todays_Lead_Record_Count.length}/${lead.today_lead_target}</h5>`;
			todaytargetDiv.appendChild(leadDiv);
		});
	}, 1000)

	// Append item and lead targets for the week
	This_weeks_Item_Target.forEach(item => {
		const itemDiv = document.createElement('div');
		itemDiv.classList.add('target-item');
		itemDiv.innerHTML = `<h5>${item.item_group}: 0/${item.item_group_target} ${item.item_group_uom}</h5>`;
		weektargetDiv.appendChild(itemDiv);
	});
	This_weeks_Lead_Target.forEach(lead => {
		const leadDiv = document.createElement('div');
		leadDiv.classList.add('target-lead');
		leadDiv.innerHTML = `<h5>Leads: ${This_weeks_Lead_record.length}/${lead.weekly_lead_target}</h5>`;
		weektargetDiv.appendChild(leadDiv);
	});

	// Append item and lead targets for the month
	This_months_Item_Target.forEach(item => {
		const itemDiv = document.createElement('div');
		itemDiv.classList.add('target-item');
		itemDiv.innerHTML = `<h5>${item.item_group}: 0/${item.item_group_target} ${item.item_group_uom}</h5>`;
		monthtargetDiv.appendChild(itemDiv);
	});
	This_months_Lead_Target.forEach(lead => {
		const leadDiv = document.createElement('div');
		leadDiv.classList.add('target-lead');
		leadDiv.innerHTML = `<h5>Leads: ${This_months_Lead_record.length}/${lead.monthly_lead_target}</h5>`;
		monthtargetDiv.appendChild(leadDiv);
	});

	// Append item and lead targets for the quarter
	This_years_Item_Target.forEach(item => {
		const itemDiv = document.createElement('div');
		itemDiv.classList.add('target-item');
		itemDiv.innerHTML = `<h5>${item.item_group}: 0/${item.yearly_amount} ${item.uom}</h5>`;
		quartertargetDiv.appendChild(itemDiv);
	});
	This_years_Lead_Target.forEach(lead => {
		const leadDiv = document.createElement('div');
		leadDiv.classList.add('target-lead');
		leadDiv.innerHTML = `<h5>Leads: ${This_quarters_Lead_record.length}/${This_Quarters_Lead_Value['total']}</h5>`;
		quartertargetDiv.appendChild(leadDiv);
	});

	// Append item and lead targets for the year
	This_years_Item_Target.forEach(item => {
		const itemDiv = document.createElement('div');
		itemDiv.classList.add('target-item');
		itemDiv.innerHTML = `<h5>${item.item_group}: 0/${item.yearly_amount} ${item.uom}</h5>`;
		yeartargetDiv.appendChild(itemDiv);
	});
	This_years_Lead_Target.forEach(lead => {
		const leadDiv = document.createElement('div');
		leadDiv.classList.add('target-lead');
		leadDiv.innerHTML = `<h5>Leads: ${This_Years_Lead_Record.length}/${lead.yearly_amount}</h5>`;
		yeartargetDiv.appendChild(leadDiv);
	});
}


frappe.pages['target-dashboard'].on_page_load = function (wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Target Dashboard',
		single_column: true
	});

	// Fetching sales person target allocations
	frappe.call({
		method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_sales_person_target_allocations",
		callback: (Sales_Person_Target_Response) => {
			Sales_Person_Target_Response_Records = Sales_Person_Target_Response.message;

			// Extracting quantity records
			Sales_Person_Quantity_Records = Sales_Person_Target_Response_Records[0].target_quantity_summary;

			// Extracting lead records
			Sales_Person_Lead_Records = Sales_Person_Target_Response_Records[0].lead_summary;

			// Calculating the yearly amount for quantity targets
			This_years_Item_Target = calculateYearlyTargetByGroup(Sales_Person_Quantity_Records);

			// Calculating the quarterly lead
			This_Quarters_Lead_Value = calculateQuarterlyLead(Sales_Person_Lead_Records);

			// Calculating the yearly lead
			This_years_Lead_Target = calculateYearlyLead(Sales_Person_Lead_Records)

			// Loop through the quantity records and check for today's target
			Sales_Person_Quantity_Records.forEach(function (target) {
				if (today >= target.week_start && today <= target.week_end) {
					Todays_Quantity_Record.push(target);

					Todays_Item_Target.push({
						item_group: target.item_group,
						item_group_target: target.daily_quantity_target,
						item_group_uom: target.uom
					});

					This_weeks_Item_Target.push({
						item_group: target.item_group,
						item_group_target: target.weekly_quantity_target,
						item_group_uom: target.uom
					});

					This_months_Item_Target.push({
						item_group: target.item_group,
						item_group_target: target.monthly_quantity_target,
						item_group_uom: target.uom
					});
				}
			});

			// Loop through the lead records and check for today's target
			Sales_Person_Lead_Records.forEach(function (target) {
				if (today >= target.week_start && today <= target.week_end) {
					Todays_Lead_Target.push({
						today_lead_target: target.daily_lead_target
					});

					This_weeks_Lead_Target.push({
						weekly_lead_target: target.weekly_lead_target
					});

					This_months_Lead_Target.push({
						monthly_lead_target: target.monthly_lead_target
					});
				}
			});

			// Calling the appending function 
			appendTodaysTarget();

			// Calling the appending function of lead records
			appendLeadRecordsToTable();

			// Calling the appending function of lead records
			appendSalesOrderRecordsToTable();

			// // 
			// setTimeout(() => {
			// 	console.log(eval(Final_Card_Quantity.join("+")))
			// }, 1000)
		}
	});

	// Setting page title padding
	document.getElementsByClassName('page-title')[0].style.padding = "0px";


	// Rendering the HTML File and passing the data in props
	$(frappe.render_template("target_dashboard", {})).appendTo(page.body);
}
