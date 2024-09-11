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
var Yesterday_Lead_Record;
var This_weeks_Lead_record;
var Last_weeks_Lead_record;
var This_months_Lead_record;
var Last_months_Lead_record;
var This_quarters_Lead_record;
var This_Years_Lead_Record;
var Last_Years_Lead_Record;
var This_Quarters_Lead_Value;
var Sales_Orders_Records;
var Current_Quarter;
var Todays_Sales_Order_Record;
var Yesterdays_Sales_Order_Record;
var This_weeks_Sales_Order_record;
var Last_weeks_Sales_Order_record;
var This_months_Sales_Order_record;
var Last_months_Sales_Order_record;
var This_Years_Sales_Order_record;
var Last_Years_Sales_Order_record;
var sub_sales_person_list;


// ************* Function to get the current quarter  ************ //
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

// ************* Assigning the current quarter  ************ //
Current_Quarter = getCurrentQuarter();

// ************* Function to calculate the Lead Quarterly Total  ************ //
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

// ************* Function to calculate Yearly Total for each Item Group  ************ //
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

// ************* Function to Calculate Yearly Total of the Lead  ************ //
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


// *-*-*--*-*-*-**-*-*--*-*-*-* LEAD LOGIC *-*-*--*-*-*-**-*-*--*-*-*-* //
// ************* Function to Fetch the Lead Records  ************ //
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_leads_records_based_on_sales_person",
	callback: (response) => {
		Lead_Records = response.message;
	}
})

// ************* Function to Populate the Lead Report Table  ************ //
function appendLeadRecordsToTable() {
	const leadTableBody = document.getElementById('lead-report-data');
	leadTableBody.innerHTML = '';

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

// ************* Function for the Lead from and to date  ************ //
function leadToDateFilter() {
	const leadFromDate = document.getElementById('lead_from_date');
	const leadToDate = document.getElementById('lead_to_date');
	const leadTableBody = document.getElementById('lead-report-data');
	leadToDate.addEventListener('change', (e) => {
		console.log(e.target);
		frappe.call({
			method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.filter_leads_by_date",
			args: {
				from_date: leadFromDate.value,
				to_date: leadToDate.value
			},
			callback: (response) => {
				const filtered_lead_records = response.message;
				leadTableBody.innerHTML = "";
				filtered_lead_records.forEach(lead => {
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
				})
			}
		})
	})
}

// ************* Function for the Lead Filter  ************ //
function leadFilterFunction() {
	const filterSelectEle = document.querySelector('.lead_filters_selection');
	const leadTableBody = document.getElementById('lead-report-data');

	// Helper function to create table rows
	function createTableRows(records) {
		return records.map(lead => {
			return `
				<tr>
					<td><a href="/app/lead/${lead.name}">${lead.name}</a></td>
					<td>${lead.lead_name}</td>
					<td>${lead.company_name}</td>
					<td>${lead.industry}</td>
					<td>${lead.mobile_no}</td>
					<td>${lead.qualification_status}</td>
				</tr>
			`;
		}).join('');
	}

	filterSelectEle.addEventListener('change', (e) => {
		const value = e.target.value.toLowerCase();
		let records = [];

		switch (value) {
			case 'all':
				appendLeadRecordsToTable();
				return; // Exit early to prevent clearing and appending
			case 'today':
				records = Todays_Lead_Record;
				break;
			case 'yesterday':
				records = Yesterday_Lead_Record;
				break;
			case 'this week':
				records = This_weeks_Lead_record;
				break;
			case 'last week':
				records = Last_weeks_Lead_record;
				break;
			case 'this month':
				records = This_months_Lead_record;
				break;
			case 'last month':
				records = Last_months_Lead_record;
				break;
			case 'this year':
				records = This_Years_Lead_Record;
				break;
			case 'last year':
				records = Last_Years_Lead_Record;
				break;
			default:
				return; // Exit early if the filter value is not recognized
		}

		leadTableBody.innerHTML = createTableRows(records);
	});
}


// ************* Function to fetch todays lead count  ************ //
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_daily_lead_records_count",
	callback: (response) => {
		Todays_Lead_Record = response.message;
	}
})

// ************* Function to fetch yesterdays lead count  ************ //
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_yesterday_lead_records_count",
	callback: (response) => {
		Yesterday_Lead_Record = response.message;
	}
})

// ************* Function to fetch last weeks lead count  ************ //
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_last_weeks_lead_records_count",
	callback: (response) => {
		Last_weeks_Lead_record = response.message;
	}
})

// ************* Function to fetch this weeks lead count  ************ //
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_this_weeks_lead_records_count",
	callback: (response) => {
		This_weeks_Lead_record = response.message;
	}
})

// ************* Function to fetch this months lead count  ************ //
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_this_months_lead_records_count",
	callback: (response) => {
		This_months_Lead_record = response.message;
	}
})

// ************* Function to fetch last months lead count  ************ //
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_last_months_lead_records_count",
	callback: (response) => {
		Last_months_Lead_record = response.message;
	}
})

// ************* Function to fetch this quarters lead count  ************ //
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_this_quarters_lead_records_count",
	callback: (response) => {
		This_quarters_Lead_record = response.message;
	}
})

// ************* Function to fetch this years lead count  ************ //
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_this_years_lead_records_count",
	callback: (response) => {
		This_Years_Lead_Record = response.message;
	}
})

// ************* Function to fetch last years lead count  ************ //
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_last_years_lead_records_count",
	callback: (response) => {
		Last_Years_Lead_Record = response.message;
	}
})


// *-*-*--*-*-*-**-*-*--*-*-*-* SALES ORDER LOGIC *-*-*--*-*-*-**-*-*--*-*-*-* //
// ************* Function to Fetch the Sales Order Records  ************ //
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_sales_order_records_based_on_sales_person",
	callback: (response) => {
		Sales_Orders_Records = response.message;
	}
})

// ************* Function to fetch todays Sales Order count  ************ //
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_daily_sales_order_records_count",
	callback: (response) => {
		Todays_Sales_Order_Record = response.message;
	}
})

// ************* Function to fetch yesterdays Sales Order count  ************ //
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_yesterdays_sales_order_records_count",
	callback: (response) => {
		Yesterdays_Sales_Order_Record = response.message;
	}
})

// ************* Function to fetch this weeks Sales Order count  ************ //
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_this_weeks_sales_order_records_count",
	callback: (response) => {
		This_weeks_Sales_Order_record = response.message;
	}
})

// ************* Function to fetch last weeks Sales Order count  ************ //
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_last_weeks_sales_order_records_count",
	callback: (response) => {
		Last_weeks_Sales_Order_record = response.message;
	}
})

// ************* Function to fetch this months Sales Order count  ************ //
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_this_months_sales_order_records_count",
	callback: (response) => {
		This_months_Sales_Order_record = response.message;
	}
})

// ************* Function to fetch last months Sales Order count  ************ //
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_last_months_sales_order_records_count",
	callback: (response) => {
		Last_months_Sales_Order_record = response.message;
	}
})

// ************* Function to fetch this years Sales Order count  ************ //
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_this_years_sales_order_records_count",
	callback: (response) => {
		This_Years_Sales_Order_record = response.message;
	}
})

// ************* Function to fetch last years Sales Order count  ************ //
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_last_years_sales_order_records_count",
	callback: (response) => {
		Last_Years_Sales_Order_record = response.message;
	}
})

// ************* Function for the Sales Order from and to date  ************ //
function SalesOrderToDateFilter() {
	const SalesOrderFromDate = document.getElementById('sales_order_from_date');
	const SalesOrderToDate = document.getElementById('sales_order_to_date');
	const SalesOrderTableBody = document.getElementById('sales-order-report-data');
	SalesOrderToDate.addEventListener('change', (e) => {
		frappe.call({
			method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.filter_sales_order_by_date",
			args: {
				from_date: SalesOrderFromDate.value,
				to_date: SalesOrderToDate.value
			},
			callback: (response) => {
				const filtered_sales_order_records = response.message;
				SalesOrderTableBody.innerHTML = "";
				filtered_sales_order_records.forEach(so => {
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
								SalesOrderTableBody.appendChild(row);
							}
						})
					})
				});
			}
		})
	})
}

// ************* Function to Populate the Sales Order Report Table   ************ //
function appendSalesOrderRecordsToTable() {
	const salesOrderTableBody = document.getElementById('sales-order-report-data');
	salesOrderTableBody.innerHTML = "";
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
				}
			})
		})
	});
}

// ************* Function for the Sales Order Filter  ************ //
function salesOrderFilterFunction() {
	const filterSelectEle = document.querySelector('.sales_order_filters_selection');
	const salesOrderTableBody = document.getElementById('sales-order-report-data');

	// Helper function to process items and append rows to the table
	const appendSalesOrderRows = (salesOrders) => {
		salesOrderTableBody.innerHTML = ''; // Clear the table

		// Loop through sales orders
		salesOrders.forEach(so => {
			const finalLitreQuantities = [];
			so.items.forEach(item => {
				frappe.call({
					method: "frappe.client.get",
					args: {
						doctype: "Item",
						name: item.item_name,
					},
					callback: (response) => {
						const uomTable = response.message.uoms;
						const uomConversionFactor = parseFloat(uomTable.find(data => data.uom === item.uom)?.conversion_factor || 1);
						const litreConversionFactor = parseFloat(uomTable.find(data => data.uom === "Litre")?.conversion_factor || 1);
						const finalLitreQuantity = (uomConversionFactor / litreConversionFactor) * item.qty;

						// Create and append a new row
						const row = document.createElement('tr');
						row.innerHTML = `
							<td><a href="/app/sales-order/${so.name}">${so.name}</a></td>
							<td>${so.customer}</td>
							<td>${item.item_name}</td>
							<td>${item.delivery_date}</td>
							<td>${item.uom}</td>
							<td>${item.qty}</td>
							<td>${finalLitreQuantity}</td>
						`;
						salesOrderTableBody.appendChild(row);
					}
				});
			});
		});
	};

	// Event listener for filter changes
	filterSelectEle.addEventListener('change', (e) => {
		const filterValue = e.target.value.toLowerCase();

		// Define sales order record based on selected filter
		let salesOrders = [];
		switch (filterValue) {
			case 'all':
				appendSalesOrderRecordsToTable();
				return;
			case 'today':
				salesOrders = Todays_Sales_Order_Record;
				break;
			case 'yesterday':
				salesOrders = Yesterdays_Sales_Order_Record;
				break;
			case 'this week':
				salesOrders = This_weeks_Sales_Order_record;
				break;
			case 'last week':
				salesOrders = Last_weeks_Sales_Order_record;
				break;
			case 'this month':
				salesOrders = This_months_Sales_Order_record;
				break;
			case 'last month':
				salesOrders = Last_months_Sales_Order_record;
				break;
			case 'this year':
				salesOrders = This_Years_Sales_Order_record;
				break;
			case 'last year':
				salesOrders = Last_Years_Sales_Order_record;
				break;
			default:
				salesOrderTableBody.innerHTML = '<tr><td colspan="7">No records found</td></tr>';
				return;
		}

		// Append the filtered sales order rows to the table
		appendSalesOrderRows(salesOrders);
	});
}

// ********************************* Function to append the target ********************************//
function appendTodaysTarget() {
	const todaytargetDiv = document.querySelector('.today_target');
	const weektargetDiv = document.querySelector('.weekly_target');
	const monthtargetDiv = document.querySelector('.monthly_target');
	const quartertargetDiv = document.querySelector('.quarterly_target');
	const yeartargetDiv = document.querySelector('.yearly_target');
	Todays_Item_Target.forEach(item => {
		const itemDiv = document.createElement('div');
		itemDiv.classList.add('target-item');
		itemDiv.innerHTML = `<h5>${item.item_group}: 0 /${item.item_group_target} ${item.item_group_uom}</h5>`;
		todaytargetDiv.appendChild(itemDiv);
	});
	// Append item and lead targets for today
	Todays_Lead_Target.forEach(lead => {
		const leadDiv = document.createElement('div');
		leadDiv.classList.add('target-lead');
		leadDiv.innerHTML = `<h5>Leads: ${Todays_Lead_Record.length}/${lead.today_lead_target}</h5>`;
		todaytargetDiv.appendChild(leadDiv);
	});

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

// ********************************* Sub Sales Person Function ********************************//
frappe.call({
	method: "padmavati_crm.padmavati_crm.page.target_dashboard.target_dashboard.get_sub_sales_person_list",
	callback: (response) => {
		sub_sales_person_list = response.message;
		console.log(sub_sales_person_list);
	}
})

// ********************************* Populating Sub Sales Person Table ********************************//
function populateSubSalesPersonTable() {
	const subSalesPersonContainer = document.querySelector('.sub-sales-person-container');
	const subSalesPersonTableEle = document.querySelector('#sub-sales-person-report-data');

	if (sub_sales_person_list.length > 0) {
		subSalesPersonContainer.classList.remove("hidden");

		// Clear existing rows if any
		subSalesPersonTableEle.innerHTML = '';

		sub_sales_person_list.forEach(sales_person => {
			// Create a map to store the total quantity of each item_group from sales_orders
			const salesOrdersMap = sales_person.sales_orders.reduce((map, order) => {
				if (map[order.item_group]) {
					map[order.item_group] += order.quantity;
				} else {
					map[order.item_group] = order.quantity;
				}
				return map;
			}, {});

			sales_person.items.forEach(item => {
				const salesOrderQuantity = salesOrdersMap[item.item_group] || 0;

				const row = subSalesPersonTableEle.insertRow(-1);
				row.innerHTML = `
                    <td>${sales_person.sales_person}</td>
                    <td>${item.item_group}</td>
                    <td>${salesOrderQuantity} / ${item.daily_quantity_target}</td>
                    <td>${sales_person.lead_count} / ${sales_person.daily_lead_target}</td>
                `;
			});
		});
	}
}



// ************* Frappe Page Logic  ************ //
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

			function showLoadingScreen() {
				document.getElementById('loading-screen').style.display = 'flex';
			}

			function hideLoadingScreen() {
				document.getElementById('loading-screen').style.display = 'none';
			}

			function renderTemplate() {
				showLoadingScreen();

				// ************* Simulate Delay ************ //
				setTimeout(function () {

					// ************* Populating the Number Cards  ************ // 
					appendTodaysTarget();

					// ************* Populating the Lead Table  ************ //
					appendLeadRecordsToTable();

					// ************* Populating the Sales Order Table  ************ //
					appendSalesOrderRecordsToTable();

					// ************* Lead Table Filter Logic  ************ //
					leadFilterFunction()

					// ************* Sales Order Filter Logic  ************ //
					salesOrderFilterFunction()

					// ************* Lead Date Filter  ************ //
					leadToDateFilter()

					// ************* Sales Order Date Filter  ************ //
					SalesOrderToDateFilter()

					// ************* Sub Sales Person Table Population  ************ //
					populateSubSalesPersonTable()

					// ************* Hide the Loading Screen  ************ //
					hideLoadingScreen();
				}, 1000);
			}
			renderTemplate();


		}
	});

	// ************* Setting the Page Title  ************ //
	document.getElementsByClassName('page-title')[0].style.padding = "0px";


	// ************* Rendering the Page  ************ //
	$(frappe.render_template("target_dashboard", {})).appendTo(page.body);
}
