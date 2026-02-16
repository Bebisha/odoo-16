odoo.define('kg_website_portal.dependent_membership_registration_submit', function(require) {
    "use strict";
    var publicWidget = require('web.public.widget');
    var core = require('web.core');
    var ajax = require('web.ajax');
    var rpc = require('web.rpc');
    const Dialog = require('web.Dialog');
    const {
        getDataURLFromFile
    } = require('web.utils');
    var _t = core._t;
    console.log("Dep Registrationnn")

    publicWidget.registry.dependentmemberRegistrationForm = publicWidget.Widget.extend({
        selector: '#dependent_membership_registration_form',

        events: {
            'click ._depRegistrationSubmit': '_depRegistrationSubmit',
            'click .remove_line_reg': '_removeLineReg',
            'click .remove_line_reg_doc': '_removeLineRegDoc',
            'click #hidden_box_btn': '_openWindow',
            'click .submit_capa_line': '_submitCapaLine',

        },
        //        dependendent extra page
        _openWindow: async function(ev) {
            ev.preventDefault();
            var self = this;
            var line_class = '#hidden_box'
            $(line_class).modal('show');

        },


        _submitCapaLine: async function(ev) {
            ev.preventDefault();
            var self = this;
            var $current = $(ev.currentTarget);
            //        var capa_line_id = $current.closest('.submit_capa_line').attr('line');
            var line_class = '#hidden_box'

            $(line_class).modal('hide');



        },


        //Remove Documents
        _removeLineRegDoc: async function(ev) {
            var self = this;
            $(ev.currentTarget).closest('.member_registration_doc_line').remove();
        },

        _removeLineReg: async function(ev) {
            var self = this;
            $(ev.currentTarget).closest('.member_registration_line').remove();
        },

//        start: function() {
//            var country = document.getElementById("country_id").value;
//            rpc.query({
//                model: 'member.registration',
//                method: 'check_state_website',
//                args: [country],
//            }).then(function(result) {
//                //                 state_id.value = result;
//                var state_id = document.getElementById("state_id");
//                state_id.innerHTML = "";
//                for (var i = 0; i < result.length; i++) {
//                    var option = document.createElement("option");
//                    option.value = result[i];
//                    option.text = result[i];
//                    state_id.add(option);
//                }
//            });
//        },

        image_data_pdf: function(id_name) {
            return new Promise(function(resolve, reject) {
                var self = this;
                var image_input = '';
                if (id_name != null) {
                    var file = id_name.files[0];
                    if (file) {
                        var reader = new FileReader();
                        var h = reader.readAsDataURL(file);
                        reader.onload = () => {
                            var image_input = reader.result.replace(/^data:(application\/pdf|image\/(png|jpg|jpeg));base64,/, '');
                            //            var image_input = reader.result.replace(/^data:application\/pdf;base64,/, '');
                            resolve(image_input);
                        }
                    } else {
                        resolve(image_input);
                    }
                } else {
                    resolve(image_input);
                }
            });
        },

        image_data: function(id_name) {
            return new Promise(function(resolve, reject) {
                var self = this;
                var image_input = '';
                if (id_name != null) {

                    var file = id_name.files[0];
                    if (file) {
                        var reader = new FileReader();
                        reader.readAsDataURL(file);
                        reader.onload = () => {
                            //                         image_input = reader.result;
                            image_input = reader.result.replace(/^data:image\/(png|jpg|jpeg|pdf);base64,/, '');
                            resolve(image_input);
                        }
                    } else {
                        resolve(image_input);
                    }
                } else {
                    resolve(image_input);

                }

            });
        },


        _depRegistrationSubmit: async function(ev) {
            ev.preventDefault();
            var self = this;
            var values_doc = await self.DataDoc();
            if (!values_doc['hasError']) {
            var values = await self.DataSave();
            }
            if (values) {
                if (values['is_agree']) {
                    ajax.jsonRpc(
                        '/Dependent_Registration/create/submit', 'call', values
                    ).then(function(json_data) {
                        window.location.href = "/member/depend/form?is_agree=True&registration_id=" + json_data;
                    }).catch(function(error) {
                        console.log("An error occurred while calling the ajax function:", error);
                    });
                } else {
                    ajax.jsonRpc(
                        '/Dependent_Registration/create/submit', 'call', values
                    ).then(function(json_data) {
                        window.location.href = "/member_registration/form/submit?reference=" + json_data;
                    }).catch(function(error) {
                        console.log("An error occurred while calling the ajax function:", error);
                    });
                }
            }
        },

    DataDoc: async function() {
          var self = this;
          var form = $('#dependent_registration_form');
          var values = {};
          var serialize_form = form.serializeArray();
          var doc_vals = [];
          var hasError = false;

          var rows = $(".member_registration_table_doc > tbody > tr.member_registration_doc_line");

          for (var i = 0; i < rows.length; i++) {
            var row = rows[i];
//            var expiry_date = $(row).find('input[name="expiry_date"]').val();
            var document_name = $(row).find('input[name="document_name"]').val();
            var documents_file = $(row).find('input[name="documents_file"]').val();
            var document_type = $(row).find('select[name="document_type"]').val();
            var file = $(row).find('input[type="file"]')[0];

            // Fetch the boolean field value using Ajax

            var booleanFieldValue = await $.ajax({
              url: "/Boolean-Check",
              method: "POST",
              dataType: "json",
              contentType: "application/json",
              data: JSON.stringify({
                document_type: document_type
              })
            }).done(function(response) {
              return response;
            }).fail(function(xhr, status, error) {
              console.error("Error:", xhr.status, error);
              return false;
            });

if (booleanFieldValue["result"] === true && !documents_file && document_type ) {
                    hasError = true;
                    var doc_type_name = $(row).find('select[name="document_type"] option:selected').text();
                    var dialogContent = $('<div>').text("Please add mandatory document: " + doc_type_name);
                    var dialog = new Dialog(self, {
                        title: "Warning",
                        $content: dialogContent,
                        buttons: [{
                            text: "Close",
                            classes: "btn-primary",
                            close: true
                        }]
                    });
                    dialog.open();
                    //               return;
                }//            if (booleanFieldValue["result"] === true && document_type && !expiry_date) {
//              hasError = true;
//              console.log("HAS ERROR", hasError);
//              var doc_type_name =$(row).find('select[name="document_type"] option:selected').text();
//              var dialogContent = $('<div>').text("Please add an expiry date for the document type: " +doc_type_name );
//              var dialog = new Dialog(self, {
//                title: "Warning",
//                $content: dialogContent,
//                buttons: [{
//                  text: "Close",
//                  classes: "btn-primary",
//                  close: true
//                }]
//              var dialog = new Dialog(self, {
//                title: "Warning",
//                $content: $('<div>Please add an expiry date for your documents.</div>'),
//                buttons: [{
//                  text: "Close",
//                  classes: "btn-primary",
//                  close: true
//                }]
//              });
//              dialog.open();
//              // return;
//            } else if (expiry_date) {
//              var currentDate = new Date();
//              var selectedDate = new Date(expiry_date);
//
//              if (selectedDate < currentDate) {
//                hasError = true;
//                console.log("HAS ERROR", hasError);
//                var dialog = new Dialog(self, {
//                  title: "Warning",
//                  $content: $('<div>Expiry date cannot be in the past.</div>'),
//                  buttons: [{
//                    text: "Close",
//                    classes: "btn-primary",
//                    close: true
//                  }]
//                });
//                dialog.open();
//                // return;
//              }
//            }

            values['hasError'] = hasError;

//             if (!documents_file) {
//              hasError = true;
//              alert("Please add document");
//              break;
//            }

//            if (!document_type) {
//              hasError = true;
//              alert("Please add document with document types for all lines.");
//              break;
//            }

            var file_input;
            if (file) {
              file_input = await self.image_data_pdf(file);
            }
        if (file_input) {
            doc_vals.push({
              document_type: document_type,
//              expiry_date: expiry_date,
              document_name: document_name,
              documents_file: file_input,
              name: file.files[0].name,
              type: file.files[0].type
            });
          }
}
          values['hasError'] = hasError;

          return new Promise(function(resolve, reject) {
            resolve(values);
          });
        },


        DataSave: async function() {

                    var depField = document.getElementById("dependent_type").value;
                    var dobField = document.getElementById("dob").value;
                    var maritalField = document.getElementById("marital_status").value;
                    var enteredDate = new Date(dobField);
                    var currentDate = new Date();
                    var ageInMilliseconds = currentDate - enteredDate;
                    var millisecondsPerYear = 1000 * 60 * 60 * 24 * 365.25; // accounting for leap years
                    var age = Math.floor(ageInMilliseconds / millisecondsPerYear);
                    if (age > 26 && depField === 'son')
                     {
                        alert("You cannot add a dependent(Male) whose age is above 26");
                        document.getElementById("dependent_type").value = "";
                    }
                    if (age > 21 && depField === 'daughter' && maritalField === 'married')
                    {
                    alert("You cannot add a dependent(Female) whose age is above 21 and married");
                        document.getElementById("dependent_type").value = "";
                    }
                    if (age < 60 && depField === 'father')
                     {
                    alert("You cannot add a dependent(Parent) whose age is below 60");
                        document.getElementById("dependent_type").value = "";
                    }
                    if (age < 60 && depField === 'mother')
                     {
                    alert("You cannot add a dependent(Parent) whose age is below 60");
                        document.getElementById("dependent_type").value = "";
                    }



            var nameField = document.getElementById("member_name");
            var stateField = document.getElementById("state_id");
            var countryField = document.getElementById("country_id");
            var typeField = document.getElementById("membership_type");
            //       var nationalityField = document.getElementById("nationality");
            var occupationField = document.getElementById("occupation_id");
            var professionField = document.getElementById("professions");
            var pp_validityField = document.getElementById("passport_validity");
            var visa_validityField = document.getElementById("visa_validity");
            var emirates_idField = document.getElementById("emirates_id");
            var pp_noField = document.getElementById("passport_no");
            var dobField = document.getElementById("dob");
            var photoField = document.getElementById("photo");
            var industryField = document.getElementById("kg_industry_id");



            if (nameField.value.trim() === "") {
                alert("Please enter your name!");
                return;}
//            } else if (stateField.value.trim() === "") {
//                alert("Please add State name in your Address");
//                return;
//            } else if (countryField.value.trim() === "") {
//                alert("Please add Country Name in your Address!");
//                return;
//            } else if (typeField.value.trim() === "") {
//                alert("Please enter Membership Category!");
//                return;
//            }

            //          else if (nationalityField.value.trim() === "") {
            //            alert("Please enter your Nationality!");
            //            return;
            //          }
            else if (occupationField.value.trim() === "") {
                alert("Please enter your Occupation!");
                return;
            } else if (professionField.value.trim() === "") {
                alert("Please enter your Profession!");
                return;
            } else if (pp_validityField.value.trim() === "") {
                alert("Please enter your Passport Validity!");
                return;
            } else if (visa_validityField.value.trim() === "") {
                alert("Please enter your Visa Validity!");
                return;
            } else if (emirates_idField.value.trim() === "") {
                alert("Please enter your Emirates ID!");
                return;
            } else if (pp_noField.value.trim() === "") {
                alert("Please enter your Passport Number!");
                return;
            } else if (dobField.value.trim() === "") {
                alert("Please enter your Date of Birth!");
                return;
            } else if (photoField.value.trim() === "") {
                alert("Please upload your photo!");
                return;
            }else if (industryField.value.trim() === "") {
                alert("Please enter Industry!");
                return;
            }

            var self = this;

            var form = $('#dependent_registration_form');
            var values = {};
            var serialize_form = form.serializeArray();
            var depend_members = [];


            var dep_doc_vals = []
            _.each($('.member_registration_table_doc > tbody > tr.member_registration_doc_line'),
                async function(row) {
//                    let expiry_date = $(row).find('input[name="expiry_date"]').val();
                    let document_name = $(row).find('input[name="document_name"]').val();
                    let documents_file = $(row).find('input[name="documents_file"]').val();
                    let document_type = $(row).find('select[name="document_type"]').val();
                    let file = $(row).find('input[type="file"]')[0];
//                    rpc.query({
//                        model: 'member.registration',
//                        method: 'check_mandatory',
//                        args: [document_type],
//                    }).then(function(result) {
//                        console.log("result", result)
//                        if (result) {
//                            $(row).find('input[name="expiry_date"]').attr('required', true);
//                            if (!expiry_date) {
//                                alert("Please add expiry date!");
////                                return;
//                            }
//                        } else {
//                            $(row).find('input[name="expiry_date"]').removeAttr('required');
//                        }
//                    })

                    var file_input;
                    var file_type;
                    if (file) {
                        file_input = await self.image_data_pdf(file);
                        //            console.log("doccc value===========",file.files[0].type)
                    }

                    dep_doc_vals.push({
                        'document_type': document_type,
//                        'expiry_date': expiry_date,
                        'document_name': document_name,
                        'documents_file': file_input,
                        'name': file.files[0].name,
                        'type': file.files[0].type,
                    });
                });
            values['dep_doc_vals'] = dep_doc_vals

//            if (doc_vals.length > 0) {
                let member_name = $(form).find('input[name="member_name"]').val();
                let surname = $(form).find('input[name="surname"]').val();
                let street = $(form).find('input[name="street"]').val();
                //        let street2 = $(form).find('input[name="street2"]').val();
                let city = $(form).find('input[name="city"]').val();
                let state_id = $(form).find('select[name="state_id"]').val();
                let zip = $(form).find('input[name="zip"]').val();
                let country_id = $(form).find('select[name="country_id"]').val();
                let membership_type = $(form).find('select[name="membership_type"]').val();
                let tel_no = $(form).find('input[name="tel_no"]').val();
                let country_code = $(form).find('select[name="country_code"]').val();
                let whatsapp_no = $(form).find('input[name="whatsapp_no"]').val();
                let email = $(form).find('input[name="email"]').val();
                //        let nationality = $(form).find('select[name="nationality"]').val();
                let gender = $(form).find('select[name="gender"]').val();
                let dependent_type = $(form).find('select[name="dependent_type"]').val();
                let religion_id = $(form).find('select[name="religion_id"]').val();
                //        let religion = $(form).find('select[name="religion"]').val();
                let marital_status = $(form).find('select[name="marital_status"]').val();
                let dob = $(form).find('input[name="dob"]').val();
                let residence = $(form).find('input[name="residence"]').val();
                let occupation_id = $(form).find('select[name="occupation_id"]').val();
                let professions = $(form).find('select[name="professions"]').val();
                //        let employer_id = $(form).find('select[name="employer_id"]').val();
                let kg_industry_id = $(form).find('select[name="kg_industry_id"]').val();
                //        let industry = $(form).find('input[name="industry"]').val();
//                let designation = $(form).find('input[name="designation"]').val();
                let employed_with = $(form).find('input[name="employed_with"]').val();
                let designation_id = $(form).find('select[name="kg_designation_id"]').val();
                let passport_no = $(form).find('input[name="passport_no"]').val();
                let passport_validity = $(form).find('input[name="passport_validity"]').val();
                let visa_validity = $(form).find('input[name="visa_validity"]').val();
                let emirates_id = $(form).find('input[name="emirates_id"]').val();
                let is_agree = $(form).find('input[name="is_agree"]').is(":checked"); // get the value of checkbox
                let is_parents = $(form).find('input[name="is_parents"]').is(":checked"); // get the value of checkbox
                let registration_no = $(form).find('input[name="registration_no"]').val(); // get the value of checkbox

                var photo_value = document.getElementById('photo') && document.getElementById('photo').value;
                if (photo_value) {
                    var photo_value_data = await self.image_data(document.getElementById('photo'));
                    values['photo'] = photo_value_data;

                }


                values['member_name'] = member_name
                values['surname'] = surname
                values['street'] = street
                //        values['street2'] = street2
                values['city'] = city
                values['state_id'] = state_id
                values['zip'] = zip
                values['country_id'] = country_id
                values['membership_type'] = membership_type
                values['tel_no'] = tel_no
                values['country_code'] = country_code
                values['whatsapp_no'] = whatsapp_no
                values['email'] = email
                //        values['nationality'] = nationality
                values['gender'] = gender
                values['dependent_type'] = dependent_type
                values['religion_id'] = religion_id
                values['residence'] = residence
                values['marital_status'] = marital_status
                values['dob'] = dob
                values['occupation_id'] = occupation_id
                values['professions'] = professions
                values['employed_with'] = employed_with
                //        values['employer_id'] = employer_id
                values['kg_industry_id'] = kg_industry_id
                values['designation_id'] = designation_id
                values['passport_no'] = passport_no
                values['passport_validity'] = passport_validity
                values['visa_validity'] = visa_validity
                values['emirates_id'] = emirates_id
                values['is_agree'] = is_agree
                values['is_parents'] = is_parents
                values['registration_no'] = registration_no
//            } else {
//                alert("Please Attach Documents");
//                return;
//            }
            return new Promise(function(resolve, reject) {
                resolve(values);
            });
        },

    });



    $(".add_total_line").click(function() {
        var $new_row = $('.add_extra_member').clone(true);
        $new_row.removeClass('d-none');
        $new_row.removeClass('add_extra_member');
        $new_row.addClass('member_registration_line');
        $new_row.insertBefore($('.add_extra_member'));
        _.each($new_row.find('td'), function(val) {
            $(val).find('input').attr('required', 'required');
        });
    });
//    $(".add_total_line_doc").click(function() {
//        var $new_row = $('.add_extra_member_doc').clone(true);
//        $new_row.removeClass('d-none');
//        $new_row.removeClass('add_extra_member_doc');
//        $new_row.addClass('member_registration_doc_line');
//        $new_row.insertBefore($('.add_extra_member_doc'));
//        _.each($new_row.find('td'), function(val) {
//            $(val).find('input').attr('required', 'required');
//        });
//
//    });

});