const targetSelectEle = document.getElementById("targetTemplateSelect");
const targetBodyEle = document.getElementById("targetBody");
let currentYear = parseInt(new Date().getFullYear());

targetSelectEle.addEventListener("change", (e) => {
    let monthSelected = e.target.value;
    frappe.call({
        method: "silverblue_otp.py.targetTemplate.targetTemplateData",
        args: {
            docname: cur_frm.doc.custom_target_template,
            month: targetSelectEle.value,
            year: currentYear
        },
        callback: (r) => {
            if (r.message) {
                targetBodyEle.innerHTML = "";
                r.message.forEach((data) => {
                    const row = document.createElement("tr");
                    const itemGroupCell = document.createElement("td");
                    itemGroupCell.textContent = data.itemGroup;
                    const targetCell = document.createElement("td");
                    targetCell.textContent = data.target;
                    row.appendChild(itemGroupCell);
                    row.appendChild(targetCell);
                    targetBodyEle.appendChild(row);
                });
            } else {
                frappe.msgprint(__("No data found for the selected month and year."));
            }
        }
    });
});
