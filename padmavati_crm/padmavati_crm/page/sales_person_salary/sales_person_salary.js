let SalesPersonsDesignations = [];
let OtherData = [];
let monthsData = [];
let monthDates = [];
let salesPersonData = [];

// Function to fetch Sales Persons Designations
function fetchSalesPersonsDesignations() {
    return new Promise((resolve, reject) => {
        frappe.call({
            method: "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.fetchAllSalesPersonsDesignation",
            callback: (r) => {
                if (r.message) {
                    r.message.map(data => {
                        SalesPersonsDesignations.push(data.name);
                    });
                    resolve();
                } else {
                    reject('Error fetching Sales Persons Designations');
                }
            }
        });
    });
}

// Function to fetch Sales Persons
function fetchOtherData() {
    return new Promise((resolve, reject) => {
        frappe.call({
            method: "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.fetchSalesPersons",
            callback: (r) => {
                if (r.message) {
                    r.message.map(data => {
                        OtherData.push(data.name);
                    });
                    resolve();
                } else {
                    reject('Error fetching Other Data');
                }
            }
        });
    });
}

// Function to fetch months
function fetchMonthsData() {
    return new Promise((resolve, reject) => {
        frappe.call({
            method: "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.fetchMonths",
            callback: (r) => {
                if (r.message) {
                    const months = r.message.Months;
                    const currentMonth = r.message.Current_Month;
                    monthsData = {
                        Current_Month: currentMonth,
                        Months: months
                    };
                    resolve();
                } else {
                    reject('Error fetching months data');
                }
            }
        });
    });
}

// Function to fetch months dates
function fetchMonthsDates() {
    return new Promise((resolve, reject) => {
        frappe.call({
            method: "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.get_dates_of_month",
            callback: (r) => {
                if (r.message) {
                    r.message.map(data => {
                        monthDates.push(data)
                    })
                    resolve();
                } else {
                    reject('Error fetching months data');
                }
            }
        });
    });
}

// Function to fetch Sales Person Data
function fetchSalesPersonData() {
    return new Promise((resolve, reject) => {
        frappe.call({
            method: "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.fetchSalesPersonDetails",
            callback: (r) => {
                if (r.message) {
                    r.message.map(data => {
                        salesPersonData.push(data)
                    })
                    resolve();
                } else {
                    reject('Error fetching months data');
                }
            }
        });
    });
}


// Rendering Select Elements
function renderSelect(ele, data) {
    ele.innerHTML = '';
    const defaultOption = document.createElement('option');
    defaultOption.value = 'All';
    defaultOption.textContent = 'All';
    ele.appendChild(defaultOption);
    const currentMonth = data.Current_Month;
    const months = data.Months;
    if (months) {
        months.forEach(month => {
            const option = document.createElement('option');
            option.value = month;
            option.textContent = month;
            if (month === currentMonth) {
                option.selected = true;
            }
            ele.appendChild(option);
        });
    }
    else {
        data.forEach(item => {
            const option = document.createElement('option');
            option.value = item;
            option.textContent = item;
            ele.appendChild(option);
        });
    }
}

// Rendering Table Headers
function renderMonthHeaders(ele, data) {
    data.forEach(date => {
        const th = document.createElement('th');
        th.textContent = date;
        th.style.width = '100px';
        th.style.textAlign = 'center';
        ele.appendChild(th);
    });
}

// Rendering Table Body
function renderTableBody(ele, data) {
    data.forEach((rowData, index) => {
        const tr = document.createElement('tr');
        const tdId = document.createElement('td');
        tdId.textContent = index + 1;
        tr.appendChild(tdId);
        const tdEmployeeId = document.createElement('td');
        tdEmployeeId.textContent = rowData.EmployeeId || '';
        tr.appendChild(tdEmployeeId);
        const tdSalesPersonName = document.createElement('td');
        tdSalesPersonName.textContent = rowData.SalesPersonName || '';
        tr.appendChild(tdSalesPersonName);
        const tdDesignation = document.createElement('td');
        tdDesignation.textContent = rowData.Designation || '';
        tr.appendChild(tdDesignation);
        const tdDOJ = document.createElement('td');
        tdDOJ.textContent = rowData.DOJ || '';
        tr.appendChild(tdDOJ);
        if (rowData.data && Array.isArray(rowData.data)) {
            rowData.data.forEach(targetRecord => {
                const tdTarget = document.createElement('td');
                const targetAchieved = targetRecord.targetAcheived || 0; 
                const targetAllocated = targetRecord.targetAllocated || 0;
                tdTarget.textContent = `${targetAchieved} / ${targetAllocated}`; 
                tdTarget.style.textAlign = 'center';
                tr.appendChild(tdTarget);
            });
        }
        ele.appendChild(tr);
    });
}





// Function to render the page after all data is fetched
function renderPage(wrapper) {
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Sales Person Salary',
        single_column: true
    });
    document.getElementsByClassName('page-title')[0].style.padding = "0px 15px";

    // ************* Rendering the Page  ************ //
    $(frappe.render_template("sales_person_salary", {})).appendTo(page.body);
    // Render Designations
    const designation_select_ele = document.querySelector('select[name="designationList"]');
    renderSelect(designation_select_ele, SalesPersonsDesignations);
    // Render Sales Persons
    const salesPerson_select_ele = document.querySelector('select[name="salesPersonsList"]');
    renderSelect(salesPerson_select_ele, OtherData)
    // Render Months
    const months_select_ele = document.querySelector('select[name="monthList"]')
    renderSelect(months_select_ele, monthsData)
    // Render Table Headers
    const tableHeader_ele = document.querySelector('table thead tr');
    renderMonthHeaders(tableHeader_ele, monthDates)
    // Render Table Body
    const tableBody_ele = document.querySelector('table tbody');
    renderTableBody(tableBody_ele, salesPersonData)
}

frappe.pages['sales-person-salary'].on_page_load = function (wrapper) {
    Promise.all([fetchSalesPersonsDesignations(), fetchOtherData(), fetchMonthsData(), fetchMonthsDates(), fetchSalesPersonData()])
        .then(() => {
            renderPage(wrapper);
        })
        .catch((error) => {
            console.error(error);
        });
};