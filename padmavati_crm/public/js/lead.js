// Custom JS file for Lead Doctype
frappe.ui.form.on('Lead', {
  refresh (frm) {
    if (frm.doc.qualification_status === 'In Process') {
      frm.add_custom_button(__('Create Customer'), function () {})
    }

    let user_email = frappe.session.user_email

    if (frm.is_new()) {
      if (!frm.doc.custom_sales_person && frappe.session.logged_in_user !== 'Administrator')    {
        // Fetch employee details based on user_email
        frappe.db
          .get_value('Employee', { user_id: user_email }, [
            'name',
            'employee_name'
          ])
          .then(response => {
            let employee = response.message

            if (!employee) {
              frappe.throw('No employee found for the logged-in user.')
              return
            }

            // Fetch sales person details based on employee
            return frappe.db.get_value(
              'Sales Person',
              { employee: employee.name },
              ['name', 'custom_employee_designation']
            )
          })
          .then(response => {
            let sales_person = response.message

            if (!sales_person) {
              frappe.throw('No sales person found for the employee.')
              return
            }

            // Set custom sales person field value
            frm.set_value('custom_sales_person', sales_person.name)
            frm.refresh_field('custom_sales_person')

            // Set query for custom_lead_group based on the sales person's designation
            frm.set_query('custom_lead_group', function () {
              return {
                query: 'padmavati_crm.controllers.queries.lead_query',
                filters: {
                  custom_is_lead_group: 1,
                  salesPersonDesignation:
                    sales_person.custom_employee_designation
                }
              }
            })
          })
          .catch(err => {
            console.error(err)
          })
      } else {
        // If the logged-in user is Administrator, set default value for custom_sales_person
        // frm.set_value('custom_sales_person', '')
        // frm.refresh_field('custom_sales_person')
      }
    }
   if (!frm.is_new()) {
            frm.add_custom_button("Create Survey Form", function() {
                // Get employee for current user
                frappe.call({
                    method: "frappe.client.get_value",
                    args: {
                        doctype: "Employee",
                        filters: { user_id: frappe.session.user },
                        fieldname: "name"
                    },
                    callback: function(r) {
                        let employee_id = r.message ? r.message.name : null;

                        frappe.new_doc("Survey Form", {
                            reference_doctype: frm.doc.doctype,
                            reference_docname: frm.doc.name,
                            employee: employee_id,   // pass Employee ID here,
                            customer_group:frm.doc.custom_lead_group
                        });
                    }
                });
            }, __("Create"));
        }
    //for  a question list for survey
      frappe.call({
            method: "silverblue_otp.py.kyc_verification.get_kyc_question_list",
            args: {
                reference_type: "Customer Group",
                group: frm.doc.custom_lead_group,
                use_for:"Lead"
            },
            callback: function(r) {
              console.log(r);
                if (!r.message) return;
    
                const quizzes = r.message;
                const pageSize = 2;
                let currentPage = 1;
    
                const renderPage = (page) => {
                    let start = (page - 1) * pageSize;
                    let end = start + pageSize;
                    let pageQuizzes = quizzes.slice(start, end);
    
                    let html = '';
                    
                    pageQuizzes.forEach(quiz => {
                        html += `<h4>${quiz.quiz_title}</h4>`;
                        html += `<table class="table table-bordered" style="width: 100%;">`;
                        html += `
                            <thead>
                                <tr>
                                    <th>No</th>
                                    <th>Question</th>
                                </tr>
                            </thead>
                            <tbody>
                        `;
    
                        quiz.questions.forEach((q, i) => {
                            const existing = frm.doc.custom_questions_list.find(row =>
                                row.quiz === quiz.name && row.question_name === q.question
                            );
                            
                            html += `
                                <tr>
                                    <td>${i + 1}</td>
                                    <td colspan="4"><strong>${frappe.utils.escape_html(q.question_detail.question)}</strong></td>
                                </tr>
                            `;
    
                            if (existing) {
                                html += `
                                    <tr class="bg-light">
                                        <td></td>
                                        <td colspan="4">
                                            <strong>Answer:</strong> ${frappe.utils.escape_html(existing.answer)}<br>
                                            <strong>Remark:</strong> ${frappe.utils.escape_html(existing.custom_remarks || '')}
                                        </td>
                                    </tr>
                                `;
                            } else {
                                if (q.question_detail.type === "Choice" && q.options && q.options.length) {
                                    html += `
                                        <tr>
                                            <td></td>
                                            <td colspan="4">
                                                <form class="mcq-form" data-quiz="${quiz.name}" data-question="${q.question_detail.question}" data-question-id="${q.question}">
                                    `;
                                
                                    q.options.forEach((opt, idx) => {
                                        html += `
                                            <div class="form-check">
                                                <input class="form-check-input" type="radio" name="option_${q.question}" id="opt_${idx}" value="${frappe.utils.escape_html(opt)}">
                                                <label class="form-check-label" for="opt_${idx}">
                                                    ${frappe.utils.escape_html(opt)}
                                                </label>
                                            </div>
                                        `;
                                    });
                                
                                    html += `
                                                    <button type="submit" class="btn btn-sm btn-success mt-2">Submit Answer</button>
                                                </form>
                                            </td>
                                        </tr>
                                    `;
                                } else {
                                    html += `
                                        <tr>
                                            <td></td>
                                            <td colspan="4">
                                                <button 
                                                    class="btn btn-primary save-answers-btn" 
                                                    data-quiz="${quiz.name}" 
                                                    data-question="${q.question_detail.question}" 
                                                    data-question-id="${q.question}">
                                                    Add Answer
                                                </button>
                                            </td>
                                        </tr>
                                    `;
                                }
                                
                            }
                        });
    
                        html += `</tbody></table>`;
                    });
    
                    // Pagination buttons
                    let totalPages = Math.ceil(quizzes.length / pageSize);
                    html += `<div style="margin-top:10px; text-align: center;">`;
                    if (page > 1) {
                        html += `<button class="btn btn-sm btn-outline-primary prev-page">Previous</button>`;
                    }
                    if (page < totalPages) {
                        html += `<button class="btn btn-sm btn-outline-primary next-page" style="margin-left:10px;">Next</button>`;
                    }
                    html += `</div>`;
    
                    frm.set_df_property('custom_question_list', 'options', html);
                    frm.refresh_field('custom_question_list');
    
                    // Rebind dialog buttons
                    setTimeout(() => {
                        
                        $('.save-answers-btn').off('click').on('click', function () {
                            const quizId = $(this).data('quiz');
                            const questionText = $(this).data('question');
                            const questionId = $(this).data('question-id');
                        
                            // Find the full question object (assuming it's available in context)
                            const questionObj = quizzes
                                .flatMap(qz => qz.questions)
                                .find(q => q.question === questionId);
                        
                                let dialogFields = [
                                    {
                                        label: 'Question',
                                        fieldname: 'question',
                                        fieldtype: 'HTML',
                                        options: `<div style="margin-bottom:10px;"><strong>${questionText}</strong></div>`
                                    }
                                ];
                                
                                const qDetail = questionObj.question_detail;
                                
                                if (qDetail.type === "Choices") {
                                    if (qDetail.multiple) {
                                        // Multi-select with checkboxes
                                        for (let i = 1; i <= 4; i++) {
                                            const opt = qDetail[`option_${i}`];
                                            if (opt) {
                                                dialogFields.push({
                                                    fieldtype: 'Check',
                                                    fieldname: `option_${i}`,
                                                    label: opt
                                                });
                                            }
                                        }
                                    } else {
                                        // Single-select with Select field
                                        const options = [];
                                        for (let i = 1; i <= 4; i++) {
                                            const opt = qDetail[`option_${i}`];
                                            if (opt) options.push(opt);
                                        }
                                        dialogFields.push({
                                            label: 'Select Answer',
                                            fieldname: 'answer',
                                            fieldtype: 'Select',
                                            reqd: 1,
                                            options: options.join('\n')
                                        });
                                    }
                                } else {
                                    // Default to text input
                                    dialogFields.push({
                                        label: 'Answer',
                                        fieldname: 'answer',
                                        fieldtype: 'Small Text',
                                        reqd: 1
                                    });
                                }
                                
                                dialogFields.push({
                                    label: 'Remark',
                                    fieldname: 'remark',
                                    fieldtype: 'Data'
                                });
                                
                        
                            const dialog = new frappe.ui.Dialog({
                                title: 'Add Answer',
                                fields: dialogFields,
                                primary_action_label: 'Submit',
                                primary_action(values) {
                                    // frm.add_child('questions', {
                                    //     quiz: quizId,
                                    //     question_name: questionId,
                                    //     question: questionText,
                                    //     answer: values.answer,
                                    //     custom_remarks: values.remark
                                    // });
                        
                                    frm.refresh_field('questions');
                                    frm.save().then(() => {
                                        frappe.msgprint('Answer saved');
                                        dialog.hide();
                                        renderPage(currentPage); // refresh current page
                                    });
                                    let answerValue = "";
                                    if (qDetail.type === "Choices" && qDetail.multiple) {
                                        let selectedAnswers = [];
                                        for (let i = 1; i <= 4; i++) {
                                            if (values[`option_${i}`]) {
                                                selectedAnswers.push(qDetail[`option_${i}`]);
                                            }
                                        }
                                        answerValue = selectedAnswers.join(", "); // or save as JSON string
                                    } else {
                                        answerValue = values.answer;
                                    }
                                    
                                    frm.add_child('custom_questions_list', {
                                        quiz: quizId,
                                        question_name: questionId,
                                        question: questionText,
                                        answer: answerValue,
                                        custom_remarks: values.remark
                                    });
                                }
                            });
                        
                            dialog.show();
                        });
                        
                    
                        // Handle MCQ-type (Choice) questions
                        $('.mcq-form').off('submit').on('submit', function (e) {
                            e.preventDefault();
                    
                            const form = $(this);
                            const selected = form.find('input[type="radio"]:checked').val();
                    
                            if (!selected) {
                                frappe.msgprint("Please select an option.");
                                return;
                            }
                    
                            const quizId = form.data('quiz');
                            const questionText = form.data('question');
                            const questionId = form.data('question-id');
                    
                            frm.add_child('custom_questions_list', {
                                quiz: quizId,
                                question_name: questionId,
                                question: questionText,
                                answer: selected,
                                custom_remarks: ""
                            });
                    
                            frm.refresh_field('custom_questions_list');
                            frm.save().then(() => {
                                frappe.msgprint('Answer saved');
                                renderPage(currentPage); // refresh current page
                            });
                        });
                    
                        // Pagination: Previous
                        $('.prev-page').on('click', () => {
                            if (currentPage > 1) {
                                currentPage--;
                                renderPage(currentPage);
                            }
                        });
                    
                        // Pagination: Next
                        $('.next-page').on('click', () => {
                            let totalPages = Math.ceil(quizzes.length / pageSize);
                            if (currentPage < totalPages) {
                                currentPage++;
                                renderPage(currentPage);
                            }
                        });
                    }, 100);
                    
                };
    
                renderPage(currentPage);
            }
        });
  },

  // Fetching the child table from the customer group child table based on the Customer Lead Group
  custom_lead_group (frm) {
    // Clear the table if custom_lead_group is empty
    if (!frm.doc.custom_lead_group) {
      frm.clear_table('custom_document_checklist')
      frm.refresh_field('custom_document_checklist')
      return
    }
    // If custom_lead_group has a value, fetch and append mandatory documents
    if (frm.doc.custom_lead_group) {
      frappe.call({
        method: 'frappe.client.get',
        args: {
          doctype: 'Customer Group',
          name: frm.doc.custom_lead_group
        },
        callback: response => {
          if (response.message) {
            // Clear existing rows before appending new ones
            frm.clear_table('custom_document_checklist')

            response.message.custom_document_checklist.forEach(function (doc) {
              // Only append mandatory rows
              if (doc.is_mandatory) {
                var child = frm.add_child('custom_document_checklist')
                frappe.model.set_value(
                  child.doctype,
                  child.name,
                  'document_name',
                  doc.required_documents
                )
                frappe.model.set_value(
                  child.doctype,
                  child.name,
                  'document_value',
                  ''
                )
              }
            })

            frm.refresh_field('custom_document_checklist')
          }
        }
      })
    }
  }
})

/**
 * Recursively fetch all nested territories based on parentTerritories hierarchy.
 * @param {String} parentTerritory - The starting territory (sales person's territory).
 * @param {Array} parentTerritories - List of territory types (excluding "Area").
 * @returns {Promise<Array>} - A list of Area territories.
 */
function getNestedTerritories (parentTerritory, parentTerritories) {
  return new Promise((resolve, reject) => {
    console.log(parentTerritory, parentTerritories)
    let currentType = parentTerritories.shift() // Get first type (e.g., District)

    if (!currentType) {
      return resolve([]) // No more levels to process
    }

    frappe
      .call({
        method: 'frappe.client.get_list',
        args: {
          doctype: 'Territory',
          filters: {
            custom_parent_territory_type: currentType,
            parent_territory: parentTerritory
          },
          fields: ['name']
        }
      })
      .then(response => {
        console.log('response', response)
        if (response.message && response.message.length > 0) {
          let childTerritories = response.message.map(t => t.name)
          console.log(
            `Territories under ${parentTerritory} (Type: ${currentType}):`,
            childTerritories
          )

          // If we have more levels to process, recurse deeper
          if (parentTerritories.length > 0) {
            let nestedPromises = childTerritories.map(child =>
              getNestedTerritories(child, [...parentTerritories])
            )

            return Promise.all(nestedPromises).then(results => {
              return resolve(results.flat())
            })
          } else {
            // Last level before "Area", return collected territories
            return resolve(childTerritories)
          }
        } else {
          return resolve([]) // No child territories found
        }
      })
      .catch(err => reject(err))
  })
}
