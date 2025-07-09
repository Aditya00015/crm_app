// Copyright (c) 2025, Sanskar and contributors
// For license information, please see license.txt

frappe.ui.form.on("KYC Verification", {
  refresh: function(frm) {
      frappe.call({
          method: "silverblue_otp.py.kyc_verification.get_kyc_question_list",
          args: {
              use_for: "Survey Form",
          },
          callback: function(r) {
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
                          const existing = frm.doc.lms_quiz_result.find(row =>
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
  
                  frm.set_df_property('question_list', 'options', html);
                  frm.refresh_field('question_list');
  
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
                      
                                  frm.refresh_field('lms_quiz_result');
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
                                  
                                  frm.add_child('lms_quiz_result', {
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
                  
                          frm.add_child('lms_quiz_result', {
                              quiz: quizId,
                              question_name: questionId,
                              question: questionText,
                              answer: selected,
                              custom_remarks: ""
                          });
                  
                          frm.refresh_field('lms_quiz_result');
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
  reference_type: function(frm) {
      frm.set_value({
        "reference_name": "",
        "name1": "",
        "contact_no": "",
        "group": "",
        "address": "",
        
    });
  
  },
    reference_name: function(frm) {
     
      const referenceMappings = {
          "Customer": "customer_name",
          "Supplier": "supplier_name",
          "Employee": "employee_name",
          "Sales Partner": "partner_name",
          
      };
  
      const fieldName = referenceMappings[frm.doc.reference_type];
      
  
      if (fieldName && frm.doc.reference_name) {
          frappe.db.get_value(frm.doc.reference_type, frm.doc.reference_name, fieldName, function(value) {
              if (value) {
                  console.log(value[fieldName]);
                  frm.set_value("name1", value[fieldName]);
                  frm.call('contact_number').then((r) => {
                    if (r.message) {
                        frm.set_value('contact_no', r.message); 
                    } 
                    frm.call('get_UserGroup').then((r)=>{
                      if(r.message){
                          frm.set_value('group', r.message); 
                      }
                    
                    frm.call('get_address').then((r) => {
                      if (r.message) {
                          let address = `${r.message.address_line1 || ''}\n${r.message.address_line2 || ''}\n${r.message.city || ''}, ${r.message.state || ''} - ${r.message.pincode || ''}\n${r.message.country || ''}`;
                          frm.set_value('address', address); 
                          console.log("Formatted Address:", address);
                      }
                  });
                })
                });
                  // frm.call('get_UserGroup').then((r)=>{
                  //   if(r.message){
                  //       console.log("User Group:", r.message);
                  //       frm.set_value('group', r.message); 
                  //   }
                  // })
              }
          });
      }
  },
  
  });
  