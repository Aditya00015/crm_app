frappe.ui.form.on("Employee", {
  ctc(frm) {
    if (frm.doc.ctc > 0.0) {
      frm.call("salesPersonOrderTarget");
    }
    if (frm.doc.ctc === null) {
      frm.set_value("custom_per_order_margin", 0);
      frm.refresh_field("custom_per_order_margin");
    }
  },
  designation(frm) {
    frm.call("fetchSundaysForSalesPerson");
  },
  refresh: function (frm) {
    var tabLinks = document.querySelectorAll(".nav-link");
    tabLinks.forEach((tabLink) => {
      tabLink.addEventListener("click", (e) => {
        const clickedText = e.target.textContent.trim();
        if (clickedText === "Salary") {
          if (!frm.doc.holiday_list) {
            frappe.throw("Fill in Holiday list!");
          }
        }
      });
    });
  },
});
