let SalesPersonsDesignations = [];
let OtherData = [];
let monthsData = [];
let monthDates = [];
let salesPersonData = [];
let Count = 10;

// Function to fetch Sales Persons Designations
function fetchSalesPersonsDesignations() {
  return new Promise((resolve, reject) => {
    frappe.call({
      method:
        "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.fetchAllSalesPersonsDesignation",
      callback: (r) => {
        if (r.message) {
          r.message.map((data) => {
            SalesPersonsDesignations.push(data.name);
          });
          resolve();
        } else {
          reject("Error fetching Sales Persons Designations");
        }
      },
    });
  });
}

// Function to fetch Sales Persons
function fetchOtherData() {
  return new Promise((resolve, reject) => {
    frappe.call({
      method:
        "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.fetchSalesPersons",
      callback: (r) => {
        if (r.message) {
          r.message.map((data) => {
            OtherData.push(data.name);
          });
          resolve();
        } else {
          reject("Error fetching Other Data");
        }
      },
    });
  });
}

// Function to fetch months
function fetchMonthsData() {
  return new Promise((resolve, reject) => {
    frappe.call({
      method:
        "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.fetchMonths",
      callback: (r) => {
        if (r.message) {
          const months = r.message.Months;
          const currentMonth = r.message.Current_Month;
          monthsData = {
            Current_Month: currentMonth,
            Months: months,
          };
          resolve();
        } else {
          reject("Error fetching months data");
        }
      },
    });
  });
}

// Function to fetch months dates
function fetchMonthsDates() {
  return new Promise((resolve, reject) => {
    frappe.call({
      method:
        "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.get_dates_of_month",
      callback: (r) => {
        if (r.message) {
          r.message.map((data) => {
            monthDates.push(data);
          });
          resolve();
        } else {
          reject("Error fetching months data");
        }
      },
    });
  });
}

// Function to fetch Sales Person Data
function fetchSalesPersonData() {
  return new Promise((resolve, reject) => {
    frappe.call({
      method:
        "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.fetchSalesPersonDetails",
      callback: (r) => {
        if (r.message) {
          r.message.map((data) => {
            salesPersonData.push(data);
          });
          resolve();
        } else {
          reject("Error fetching months data");
        }
      },
    });
  });
}

// Rendering Select Elements
function renderSelect(ele, data) {
  ele.innerHTML = "";
  const currentMonth = data.Current_Month;
  const months = data.Months;
  if (months) {
    months.forEach((month) => {
      const option = document.createElement("option");
      option.value = month;
      option.textContent = month;
      if (month === currentMonth) {
        option.selected = true;
      }
      ele.appendChild(option);
    });
  } else {
    frappe.call({
      method: "silverblue_otp.utils.commonAPIs.logged_in_sales_person_details",
      args: {
        sales_person_id: frappe.session.user,
      },
      callback: (r) => {
        if (r.message) {
          const defaultOption = document.createElement("option");
          defaultOption.value = "All";
          defaultOption.textContent = "All";
          ele.appendChild(defaultOption);
          data.forEach((item) => {
            const option = document.createElement("option");
            option.value = item;
            option.textContent = item;
            if (item === r.message.sales_person) {
              option.selected = true;
            }
            ele.appendChild(option);
          });
        }
      },
    });
  }
}

// Rendering Table Headers
function renderMonthHeaders(ele, data) {
  data.forEach((date) => {
    const th = document.createElement("th");
    th.textContent = date;
    th.style.width = "100px";
    th.style.textAlign = "center";
    ele.appendChild(th);
  });
}

// Rendering Table Body
function renderTableBody(ele, data) {
  data.forEach((rowData, index) => {
    const tr = document.createElement("tr");
    const tdId = document.createElement("td");
    tdId.textContent = index + 1;
    tr.appendChild(tdId);
    const tdEmployeeId = document.createElement("td");
    tdEmployeeId.textContent = rowData.EmployeeId || "";
    tr.appendChild(tdEmployeeId);
    const tdSalesPersonName = document.createElement("td");
    tdSalesPersonName.textContent = rowData.SalesPersonName || "";
    tr.appendChild(tdSalesPersonName);
    const tdDesignation = document.createElement("td");
    tdDesignation.textContent = rowData.Designation || "";
    tr.appendChild(tdDesignation);
    const tdDOJ = document.createElement("td");
    tdDOJ.textContent = rowData.DOJ || "";
    tr.appendChild(tdDOJ);
    if (rowData.data && Array.isArray(rowData.data)) {
      rowData.data.forEach((targetRecord) => {
        const tdTarget = document.createElement("td");
        const targetAchieved = targetRecord.targetAcheived || 0;
        const targetAllocated = targetRecord.targetAllocated || 0;
        const salary = targetRecord.salary || 0.0;
        const targetDiv = document.createElement("div");
        targetDiv.textContent = `${targetAchieved} / ${targetAllocated}`;
        targetDiv.style.textAlign = "center";
        const salaryDiv = document.createElement("div");
        salaryDiv.textContent = salary > 0 ? `Rs ${salary}` : `Rs 0.0`;
        salaryDiv.style.textAlign = "center";
        salaryDiv.style.fontSize = "14px";
        salaryDiv.style.fontWeight = "bold";
        tdTarget.appendChild(targetDiv);
        tdTarget.appendChild(salaryDiv);
        tr.appendChild(tdTarget);
      });
    }
    ele.appendChild(tr);
  });
}

// Month Change Handler
function monthChangeHandler(
  event,
  designation_select_ele,
  salesPerson_select_ele,
  tableHeader_ele,
  tableBody_ele,
  from_ele,
  to_ele
) {
  const month_name = event.target.value.trim(); // Trim to avoid extra spaces
  const current_year = new Date().getFullYear();
  const currentDesignation = designation_select_ele.value;
  const currentSalesPerson = salesPerson_select_ele.value;
  if (month_name === "Custom") {
    from_ele.classList.remove("d-none");
    to_ele.classList.remove("d-none");
    while (tableHeader_ele.children.length > 5) {
      tableHeader_ele.removeChild(tableHeader_ele.lastChild);
    }
    while (tableBody_ele.children.length > 0) {
      tableBody_ele.removeChild(tableBody_ele.lastChild);
    }
    return;
  } else {
    from_ele.classList.add("d-none");
    to_ele.classList.add("d-none");
    while (tableHeader_ele.children.length > 5) {
      tableHeader_ele.removeChild(tableHeader_ele.lastChild);
    }
    while (tableBody_ele.children.length > 0) {
      tableBody_ele.removeChild(tableBody_ele.lastChild);
    }
    frappe.call({
      method:
        "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.get_dates_of_month",
      args: {
        month_name: month_name,
        year: current_year,
      },
      callback: (r) => {
        if (r.message) {
          renderEventChangeTableHeaders(tableHeader_ele, r.message);
        }
        frappe.call({
          method:
            "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.fetchSalesPersonDetails",
          args: {
            MonthName: month_name,
            Year: current_year,
            designation: currentDesignation,
            salesPerson: currentSalesPerson,
          },
          callback: (r) => {
            if (r.message) {
              renderEventChangeTableBody(tableBody_ele, r.message);
            }
          },
        });
      },
    });
  }
}

// Designation Event Change
function designationChangeHandler(
  event,
  month_select_ele,
  salesPerson_select_ele,
  tableBody_ele,
  from_date_ele,
  to_date_ele
) {
  const current_year = new Date().getFullYear();
  frappe.call({
    method:
      "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.getSalesPersonsDesignationFilter",
    args: {
      designation: event.target.value,
    },
    callback: (r) => {
      if (r.message) {
        renderSelect(salesPerson_select_ele, r.message);
        setTimeout(() => {
          frappe.call({
            method:
              "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.fetchSalesPersonDetails",
            args: {
              MonthName:
                from_date_ele.value && to_date_ele.value
                  ? month_select_ele.value
                  : "Custom",
              Year: current_year,
              designation: event.target.value,
              salesPerson: salesPerson_select_ele.value,
            },
            callback: (r) => {
              if (r.message) {
                renderSalesPersonTableBody(tableBody_ele, r.message);
              }
            },
          });
        }, 250);
      }
    },
  });
}

// Sales Person Event Change
function salesPersonChangeHandler(
  event,
  month_select_ele,
  designation_select_ele,
  tableBody_ele
) {
  const current_year = new Date().getFullYear();
  frappe.call({
    method:
      "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.fetchSalesPersonDetails",
    args: {
      MonthName: month_select_ele.value,
      Year: current_year,
      designation: designation_select_ele.value,
      salesPerson: event.target.value,
    },
    callback: (r) => {
      if (r.message) {
        renderSalesPersonTableBody(tableBody_ele, r.message);
      }
    },
  });
}

// Rendering TeamMember Event Change
let previousValues = {
  salesPerson: "",
  designation: "",
  month: "",
};
function teamMemberChangeHandler(
  event,
  month_select_ele,
  designation_select_ele,
  salesPerson_select_ele,
  tableBody_ele,
  from_date_ele,
  to_date_ele
) {
  const current_year = new Date().getFullYear();
  const currentSalesPerson = salesPerson_select_ele.value;
  const currentDesignation = designation_select_ele.value;
  const currentMonth = month_select_ele.value;
  if (event.target.checked === true) {
    previousValues.salesPerson = currentSalesPerson;
    previousValues.designation = currentDesignation;
    previousValues.month = currentMonth;
    salesPerson_select_ele.value = "All";
    frappe.call({
      method:
        "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.fetchSalesPersonDetails",
      args: {
        MonthName: month_select_ele.value,
        Year: current_year,
        designation: designation_select_ele.value,
        salesPerson: salesPerson_select_ele.value,
      },
      callback: (r) => {
        if (r.message) {
          renderSalesPersonTableBody(tableBody_ele, r.message);
        }
      },
    });
  } else {
    salesPerson_select_ele.value = previousValues.salesPerson;
    frappe.call({
      method:
        "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.fetchSalesPersonDetails",
      args: {
        MonthName: previousValues.month,
        Year: current_year,
        designation: previousValues.designation,
        salesPerson: previousValues.salesPerson,
      },
      callback: (r) => {
        if (r.message) {
          renderSalesPersonTableBody(tableBody_ele, r.message);
        }
      },
    });
  }
}

// Rendering the Event Change Table Headers
function renderEventChangeTableHeaders(ele, data) {
  const existingHeaders = ele.querySelectorAll("th");
  if (existingHeaders.length > 5) {
    existingHeaders.forEach((th) => th.remove());
  }
  data.forEach((date) => {
    const th = document.createElement("th");
    th.textContent = date;
    th.style.width = "100px";
    th.style.textAlign = "center";
    ele.appendChild(th);
  });
}

// Rendering the Event Change Table Body
function renderEventChangeTableBody(ele, data) {
  while (ele.firstChild) {
    ele.removeChild(ele.firstChild);
  }
  data.forEach((rowData, index) => {
    const tr = document.createElement("tr");
    const tdId = document.createElement("td");
    tdId.textContent = index + 1;
    tr.appendChild(tdId);
    const tdEmployeeId = document.createElement("td");
    tdEmployeeId.textContent = rowData.EmployeeId || "";
    tr.appendChild(tdEmployeeId);
    const tdSalesPersonName = document.createElement("td");
    tdSalesPersonName.textContent = rowData.SalesPersonName || "";
    tr.appendChild(tdSalesPersonName);
    const tdDesignation = document.createElement("td");
    tdDesignation.textContent = rowData.Designation || "";
    tr.appendChild(tdDesignation);
    const tdDOJ = document.createElement("td");
    tdDOJ.textContent = rowData.DOJ || "";
    tr.appendChild(tdDOJ);
    if (rowData.data && Array.isArray(rowData.data)) {
      rowData.data.forEach((targetRecord) => {
        const tdTarget = document.createElement("td");
        const targetAchieved = targetRecord.targetAcheived || 0;
        const targetAllocated = targetRecord.targetAllocated || 0;
        const salary = targetRecord.salary || 0.0;
        tdTarget.textContent = `${targetAchieved} / ${targetAllocated}`;
        tdTarget.style.textAlign = "center";
        const salaryDiv = document.createElement("div");
        salaryDiv.textContent = salary > 0 ? `Rs ${salary}` : `Rs 0.0`;
        salaryDiv.style.textAlign = "center";
        salaryDiv.style.fontSize = "14px";
        salaryDiv.style.fontWeight = "bold";
        tdTarget.appendChild(salaryDiv);
        tr.appendChild(tdTarget);
      });
    }
    ele.appendChild(tr);
  });
}

// Rendering Designation Wise Table Body
function renderSalesPersonTableBody(ele, data) {
  while (ele.firstChild) {
    ele.removeChild(ele.firstChild);
  }
  data.forEach((rowData, index) => {
    const tr = document.createElement("tr");
    const tdId = document.createElement("td");
    tdId.textContent = index + 1;
    tr.appendChild(tdId);
    const tdEmployeeId = document.createElement("td");
    tdEmployeeId.textContent = rowData.EmployeeId || "";
    tr.appendChild(tdEmployeeId);
    const tdSalesPersonName = document.createElement("td");
    tdSalesPersonName.textContent = rowData.SalesPersonName || "";
    tr.appendChild(tdSalesPersonName);
    const tdDesignation = document.createElement("td");
    tdDesignation.textContent = rowData.Designation || "";
    tr.appendChild(tdDesignation);
    const tdDOJ = document.createElement("td");
    tdDOJ.textContent = rowData.DOJ || "";
    tr.appendChild(tdDOJ);
    if (rowData.data && Array.isArray(rowData.data)) {
      rowData.data.forEach((targetRecord) => {
        const tdTarget = document.createElement("td");
        const targetAchieved = targetRecord.targetAcheived || 0;
        const targetAllocated = targetRecord.targetAllocated || 0;
        const salary = targetRecord.salary || 0.0;
        const salaryDiv = document.createElement("div");
        salaryDiv.textContent = salary > 0 ? `Rs ${salary}` : `Rs 0.0`;
        salaryDiv.style.textAlign = "center";
        salaryDiv.style.fontSize = "14px";
        salaryDiv.style.fontWeight = "bold";
        tdTarget.textContent = `${targetAchieved} / ${targetAllocated}`;
        tdTarget.style.textAlign = "center";
        tdTarget.appendChild(salaryDiv);
        tr.appendChild(tdTarget);
      });
    }
    ele.appendChild(tr);
  });
}

// Rendering the pagination buttons
function prevButtonClick(
  designation_select_ele,
  salesPerson_select_ele,
  tableBody_ele
) {
  if (Count >= 10) {
    Count -= 10;
    frappe.call({
      method:
        "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.fetchSalesPersonDetails",
      args: {
        limit: Count,
        designation: designation_select_ele.value,
        salesPerson: salesPerson_select_ele.value,
      },
      callback: (r) => {
        if (r.message) {
          renderEventChangeTableBody(tableBody_ele, r.message);
        }
      },
    });
  }
}

// Rendering the pagination buttons
function nextButtonClick(
  designation_select_ele,
  salesPerson_select_ele,
  tableBody_ele
) {
  Count += 10;
  frappe.call({
    method:
      "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.fetchSalesPersonDetails",
    args: {
      limit: Count,
      designation: designation_select_ele.value,
      salesPerson: salesPerson_select_ele.value,
    },
    callback: (r) => {
      if (r.message) {
        renderEventChangeTableBody(tableBody_ele, r.message);
      }
    },
  });
}

// Set To Date Max Range
function setToDate(from_date_ele, to_date_ele) {
  const fromDate = new Date(from_date_ele.value);
  if (isNaN(fromDate.getTime())) return;
  const minDate = new Date(fromDate);
  const maxDate = new Date(fromDate);
  maxDate.setDate(fromDate.getDate() + 30);
  const minDateString = minDate.toISOString().split("T")[0];
  const maxDateString = maxDate.toISOString().split("T")[0];
  to_date_ele.setAttribute("min", minDateString);
  to_date_ele.setAttribute("max", maxDateString);
  if (
    to_date_ele.value &&
    (new Date(to_date_ele.value) < minDate ||
      new Date(to_date_ele.value) > maxDate)
  ) {
    to_date_ele.value = "";
  }
}

// To Date Handler
function toDateHandler(
  event,
  from_date_ele,
  tableHeader_ele,
  tableBody_ele,
  salesPerson_select_ele
) {
  frappe.call({
    method:
      "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.get_dates_from_date_range",
    args: {
      from_date: from_date_ele.value,
      to_date: event.target.value,
    },
    callback: (r) => {
      if (r.message) {
        renderEventChangeTableHeaders(tableHeader_ele, r.message);
        setTimeout(() => {
          frappe.call({
            method:
              "padmavati_crm.padmavati_crm.page.sales_person_salary.sales_person_salary.fetchSalesPersonDetails",
            args: {
              salesPerson: salesPerson_select_ele.value,
              fromDate: from_date_ele.value,
              toDate: event.target.value,
            },
            callback: (r) => {
              if (r.message) {
                renderTableBody(tableBody_ele, r.message);
              }
            },
          });
        }, 250);
      }
    },
  });
}

// Function to render the page after all data is fetched
function renderPage(wrapper) {
  var page = frappe.ui.make_app_page({
    parent: wrapper,
    title: "Sales Person Salary",
    single_column: true,
  });
  document.getElementsByClassName("page-title")[0].style.padding = "0px 15px";

  // ************* Rendering the Page  ************ //
  $(frappe.render_template("sales_person_salary", {})).appendTo(page.body);
  // Render Designations
  const designation_select_ele = document.querySelector(
    'select[name="designationList"]'
  );
  renderSelect(designation_select_ele, SalesPersonsDesignations);
  // Render Sales Persons
  const salesPerson_select_ele = document.querySelector(
    'select[name="salesPersonsList"]'
  );
  renderSelect(salesPerson_select_ele, OtherData);
  // Render Months
  const months_select_ele = document.querySelector('select[name="monthList"]');
  renderSelect(months_select_ele, monthsData);
  // Render Table Headers
  const tableHeader_ele = document.querySelector("table thead tr");
  renderMonthHeaders(tableHeader_ele, monthDates);
  // Render Table Body
  const tableBody_ele = document.querySelector("table tbody");
  renderTableBody(tableBody_ele, salesPersonData);
}

frappe.pages["sales-person-salary"].on_page_load = function (wrapper) {
  Promise.all([
    fetchSalesPersonsDesignations(),
    fetchOtherData(),
    fetchMonthsData(),
    fetchMonthsDates(),
    fetchSalesPersonData(),
  ])
    .then(() => {
      renderPage(wrapper);
      const month_select_ele = document.querySelector(
        'select[name="monthList"]'
      );
      const designation_select_ele = document.querySelector(
        'select[name="designationList"]'
      );
      const salesPerson_select_ele = document.querySelector(
        'select[name="salesPersonsList"]'
      );
      const teamMembers_ele = document.querySelector(
        'input[name="teamMembers"]'
      );
      const from_ele = document.getElementById("from");
      const to_ele = document.getElementById("to");
      const prevBtn = document.querySelector('a[id="prev_button"]');
      const nextBtn = document.querySelector('a[id="next_button"]');
      const tableHeader_ele = document.querySelector("table thead tr");
      const tableBody_ele = document.querySelector("table tbody");
      const from_date_ele = document.querySelector('input[name="from_date"]');
      const to_date_ele = document.querySelector('input[name="to_date"]');
      // Event Listener for Month Select
      month_select_ele.addEventListener("change", (event) =>
        monthChangeHandler(
          event,
          designation_select_ele,
          salesPerson_select_ele,
          tableHeader_ele,
          tableBody_ele,
          from_ele,
          to_ele
        )
      );
      designation_select_ele.addEventListener("change", (event) => {
        designationChangeHandler(
          event,
          month_select_ele,
          salesPerson_select_ele,
          tableBody_ele,
          from_date_ele,
          to_date_ele
        );
      });
      salesPerson_select_ele.addEventListener("change", (event) => {
        salesPersonChangeHandler(
          event,
          month_select_ele,
          designation_select_ele,
          tableBody_ele
        );
      });
      teamMembers_ele.addEventListener("change", (event) => {
        teamMemberChangeHandler(
          event,
          month_select_ele,
          designation_select_ele,
          salesPerson_select_ele,
          tableBody_ele,
          from_date_ele,
          to_date_ele
        );
      });
      prevBtn.addEventListener("click", () => {
        prevButtonClick(
          designation_select_ele,
          salesPerson_select_ele,
          tableBody_ele
        );
      });
      nextBtn.addEventListener("click", () => {
        nextButtonClick(
          designation_select_ele,
          salesPerson_select_ele,
          tableBody_ele
        );
      });
      from_date_ele.addEventListener("change", () => {
        setToDate(from_date_ele, to_date_ele);
      });
      to_date_ele.addEventListener("change", () => {
        toDateHandler(
          event,
          from_date_ele,
          tableHeader_ele,
          tableBody_ele,
          salesPerson_select_ele
        );
      });
    })
    .catch((error) => {
      console.error(error);
    });
};
