odoo.define('kg_website_portal.membership_registration_submit', function(require) {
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

    publicWidget.registry.memberRegistrationForm = publicWidget.Widget.extend({
        selector: '#membership_registration_form',

        events: {
            'click ._memRegistrationSubmit': '_memRegistrationSubmit',
            //            'click ._depRegistrationSubmit': '_depRegistrationSubmit',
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

        start: function loadStates() {
            var country = document.getElementById("country_id").value;
            console.log("country",country)
            var xhr = new XMLHttpRequest();
            xhr.open("GET", "/get-states?country=" + encodeURIComponent(country), true);
            xhr.onreadystatechange = function() {
                if (xhr.readyState === 4 && xhr.status === 200) {
                    var result = JSON.parse(xhr.responseText);
                    var state_id = document.getElementById("state_id");
                                console.log("state_id",state_id)

                    state_id.innerHTML = "";
                    for (var i = 0; i < result.length; i++) {
                        var option = document.createElement("option");
                        option.value = result[i];
                        option.text = result[i];
                        state_id.add(option);
                    }
                }
            };
            xhr.send();
        },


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
                            //                            console.log("document=", image_input)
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
                            //                            console.log("Reader====", reader)
                            image_input = reader.result.replace(/^data:image\/(png|jpg|jpeg|pdf);base64,/, '');
                            resolve(image_input);
                            //                            console.log("file====", image_input)
                        }
                    } else {
                        resolve(image_input);
                    }
                } else {
                    resolve(image_input);

                }

            });
        },


        _memRegistrationSubmit: async function(ev) {
//            ev.preventDefault();
            var self = this;
            var values_doc = await self.DataDoc();
            console.log("values_doc",values_doc)
            if (!values_doc['hasError']) {
                var values = await self.DataSave();
            }

            if (values) {
                /* This is for not adding spouse*/
                if (values['is_agree']) {
                    ajax.jsonRpc(
                        '/Membership_Registration/create/submit', 'call', values
                    ).then(function(json_data) {
                        window.location.href = "/member/depend/form?is_agree=True&registration_id=" + json_data;
                    }).catch(function(error) {
                        console.log("An error occurred while calling the ajax function:", error);
                    });
                } /* This is used for single and need to add parent*/
                else if ((values['is_parents']) && (values['marital_status'] === 'single')) {
                    ajax.jsonRpc(
                        '/Membership_Registration/create/submit', 'call', values
                    ).then(function(json_data) {
                        window.location.href = "/member/depend/form?is_parents=True&registration_id=" + json_data;
                    }).catch(function(error) {
                        console.log("An error occurred while calling the ajax function1:", error);
                    });
                } /*This is used for adding spouse*/
                else if (values['marital_status'] === 'married') {
                    ajax.jsonRpc(
                        '/Membership_Registration/create/submit', 'call', values
                    ).then(function(json_data) {
                        window.location.href = "/spouse/registration/form?is_agree_spouse=True&parent_id=" + json_data;
                    }).catch(function(error) {
                        console.log("An error occurred while calling the ajax function2:", error);
                    });
                } /*Incase anything above redirect this*/
                else {
                    ajax.jsonRpc(
                        '/Membership_Registration/create/submit', 'call', values
                    ).then(function(json_data) {
                        window.location.href = "/member_registration/form/submit?reference=" + json_data;
                        //                window.location.href = "/spouse/registration/form?parent_id="+json_data;
                    }).catch(function(error) {
                        console.log("An error occurred while calling the ajax function3:", error);
                    });
                }

            } else {
                console.log("No values")
            }
        },

        DataDoc: async function() {
            var self = this;
            var form = $('#registration_form');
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
                }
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

//                if (!document_type) {
//                    hasError = true;
//                    alert("Please add document with document types for all lines.");
//                    break;
//                }
                //            if (!documents_file) {
                //              hasError = true;
                //              alert("Please add document");
                //              break;
                //            }
                //            if(documents_file)
                //            { var exceededFiles = [];
                //            var file_im = await self.image_data_pdf(file);
                //            var fileSizeInBytes =file_im.length/1.33
                //               console.log("fileSizeInBytes",fileSizeInBytes)
                //                var maxSizeInBytes = 1 * 1024 * 1024; // 25MB in bytes
                //                if (fileSizeInBytes > maxSizeInBytes) {
                //                exceededFiles.push(file.name);
                //                console.log("exceeded",exceededFiles)
                ////                    hasError = true;
                ////                    alert("Some of your uploaded document exceeds the 1MB size limit. Please upload a smaller file.");
                ////                    break;
                //                 }
                //                  if (exceededFiles.length > 0) {
                //    hasError = true;
                //    alert("The following files exceed the 1MB size limit: " + exceededFiles.join(", "));
                //  }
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
            var religionField = document.getElementById("religion_id");
            var telField = document.getElementById("tel_no");
            var industryField = document.getElementById("kg_industry_id");
            var designationField = document.getElementById("kg_designation_id");


            if (nameField.value.trim() === "") {
                alert("Please enter your name!");
                return;
            } else if (stateField.value.trim() === "") {
                alert("Please add State name in your Address");
                return;
            } else if (religionField.value.trim() === "") {
                alert("Please add your Religion");
                return;
            } else if (countryField.value.trim() === "") {
                alert("Please add Country Name in your Address!");
                return;
            } else if (industryField.value.trim() === "") {
                alert("Please add your Industry!");
                return;
            }

            //          else if (nationalityField.value.trim() === "") {
            //            alert("Please enter your Nationality!");
            //            return;
            //          }
            else if (occupationField.value.trim() === "") {
                alert("Please enter your Occupation!");
                return;

            } else if (telField.value.trim() === "+971") {
                alert("Please enter your 9 digit mobile number!");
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
            }else if (designationField.value.trim() === "") {
                alert("Please enter Designation!");
                return;
            }


            var self = this;
            var form = $('#registration_form');
            var values = {};
            var serialize_form = form.serializeArray();
            var depend_members = [];

            var doc_vals = []

            _.each($('.member_registration_table_doc > tbody > tr.member_registration_doc_line'),
                async function(row) {
                    //                    let expiry_date = $(row).find('input[name="expiry_date"]').val();
                    let document_name = $(row).find('input[name="document_name"]').val();
                    let documents_file = $(row).find('input[name="documents_file"]').val();
                    let document_type = $(row).find('select[name="document_type"]').val();
                    let file = $(row).find('input[type="file"]')[0];
                    var file_input;
                    var file_type;
                    if (file) {
                        file_input = await self.image_data_pdf(file);
                    }


                    doc_vals.push({
                        'document_type': document_type,
                        //                        'expiry_date': expiry_date,
                        'document_name': document_name,
                        'documents_file': file_input,
                        'name': file.files[0].name,
                        'type': file.files[0].type,
                    });
                });
            values['doc_vals'] = doc_vals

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
            let country_code = $(form).find('select[name="country_code"]').val();
            let tel_no = $(form).find('input[name="tel_no"]').val();
            let whatsapp_no = $(form).find('input[name="whatsapp_no"]').val();
            let email = $(form).find('input[name="email"]').val();
            //        let nationality = $(form).find('select[name="nationality"]').val();
            let gender = $(form).find('select[name="gender"]').val();
            let religion_id = $(form).find('select[name="religion_id"]').val();
            //        let religion = $(form).find('select[name="religion"]').val();
            let marital_status = $(form).find('select[name="marital_status"]').val();
            let dob = $(form).find('input[name="dob"]').val();
            let residence = $(form).find('input[name="residence"]').val();
            let residence_location = $(form).find('input[name="residence_location"]').val();
            let occupation_id = $(form).find('select[name="occupation_id"]').val();
            let professions = $(form).find('select[name="professions"]').val();
            //        let employer_id = $(form).find('select[name="employer_id"]').val();
            let kg_industry_id = $(form).find('select[name="kg_industry_id"]').val();
            //        let industry = $(form).find('input[name="industry"]').val();
//            let designation = $(form).find('input[name="designation"]').val();
            let employed_with = $(form).find('input[name="employed_with"]').val();
            let designation_id = $(form).find('select[name="kg_designation_id"]').val();
            let passport_no = $(form).find('input[name="passport_no"]').val();
            let passport_validity = $(form).find('input[name="passport_validity"]').val();
            let visa_validity = $(form).find('input[name="visa_validity"]').val();
            let emirates_id = $(form).find('input[name="emirates_id"]').val();
            let is_agree = $(form).find('input[name="is_agree"]').is(":checked"); // get the value of checkbox
            let is_parents = $(form).find('input[name="is_parents"]').is(":checked"); // get the value of checkbox
            let is_agree_spouse = $(form).find('input[name="is_agree_spouse"]').is(":checked"); // get the value of checkbox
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
            values['country_code'] = country_code
            values['tel_no'] = tel_no
            values['whatsapp_no'] = whatsapp_no
            values['email'] = email
            //        values['nationality'] = nationality
            values['gender'] = gender
            values['religion_id'] = religion_id
            values['residence'] = residence
            values['residence_location'] = residence_location
            values['marital_status'] = marital_status
            values['dob'] = dob
            values['occupation_id'] = occupation_id
            values['professions'] = professions
            values['employed_with'] = employed_with
            //        values['employer_id'] = employer_id
            values['kg_industry_id'] = kg_industry_id
//            values['designation'] = designation
            values['designation_id'] = designation_id
            values['passport_no'] = passport_no
            values['passport_validity'] = passport_validity
            values['visa_validity'] = visa_validity
            values['emirates_id'] = emirates_id
            values['is_agree'] = is_agree
            values['is_parents'] = is_parents
            values['is_agree_spouse'] = is_agree_spouse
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
    $(".add_total_line_doc").click(function() {
        var $new_row = $('.add_extra_member_doc').clone(true);
        $new_row.removeClass('d-none');
        $new_row.removeClass('add_extra_member_doc');
        $new_row.addClass('member_registration_doc_line');
        $new_row.insertBefore($('.add_extra_member_doc'));
        _.each($new_row.find('td'), function(val) {
            $(val).find('input').attr('required', 'required');
        });

    });

    $('#add_dependent').on('click', function(ev) {
        const div = $('.dependent_details');
        var element = $(ev.currentTarget).closest('#add_dependent')
        var reg_id = element.attr('reg')

        var i = $('.dependent_details')[0].children.length + 1;
        var $form = $('<div class="form-field col-lg-12 row child_details">' +
            '<div class="col-lg-12">' + '<label class="label" for="name">Dependent ' + i + '</label>' +
            '</div>' +
            '<div class="form-field col-lg-6 avatar-upload">' +
            '<div class="avatar-preview" style="padding-left:300px;"' +
            '<img src="/kg_membership/static/src/img/default_avatar.png" id="avatar-preview" class="avatar-preview-image"/>' +
            '</div>' +
            '<div class="avatar-edit" style="padding-left:300px;">' +
            '<input type="file" name="d_photo_' + i + '" class="form-control" accept=".png, .jpg, .jpeg" id="d_photo_' + i + '"/>' +
            '</div>' +

            '<div class="form-field col-lg-6 ">' +
            '<input t-att-id="d_first_name_' + i + '" name="d_first_name_' + i + '" class="input-text" type="text" required="required"/>' + '<label class="label" for="children_1">Name</label>' +
            '</div>' + '<div class="form-field col-lg-6">' +
            '<input id="d_last_name' + i + '" name="d_last_name_' + i + '" class="input-text" type="text" required="required"/>' + '<label class="label" for="name">Last Name</label>' +
            '</div>' + '<div class="form-field col-lg-6">' +
            '<input id="d_dob' + i + '" name="d_dob_' + i + '" class="input-text" type="date"/>' + '<label class="label" for="d_dob">Date of Birth</label>' +
            '</div>' +
            '<div class="form-field col-lg-6">' + '<select class="input-text" name="d_gender_' + i + '" style="background: none;">' +
            '<option value="male">Male</option>' + '<option value="female">Female</option>' + '<option value="other">Others</option>' + '</select>' +
            '<label class="label" for="d_gender">Gender</label>' +
            '</div>' +
            '<div class="form-field col-lg-6">' + '<select class="input-text" name="dependent_type_' + i + '" style="background: none;" required="required">' +
            '<option value=""></option>' +
            '<option value="father">Father</option>' +
            '<option value="mother">Mother</option>' +
            '<option value="wife">Wife</option>' +
            '<option value="husband">Husband</option>' +
            '<option value="son">Son</option>' +
            '<option value="daughter">Daughter</option>' +
            '</select>' +
            '<label class="label" for="dependent_type">Dependent Type</label>' +
            '</div>' +
            '<div class="form-field col-lg-6">' +
            '<input id="industry_' + i + '" name="industry_' + i + '" class="input-text" type="text" required="required"/>' +
            '<label class="label" for="industry">Industry</label>' +
            '</div>' +
            '<div class="form-field col-lg-6">' +
            '<input id="passport_no_' + i + '" name="passport_no_' + i + '" class="input-text" type="text"  required="required"/>' +
            '<label class="label" for="passport_no">Passport No</label>' +
            '</div>' +
            '<div class="form-field col-lg-6">' +
            '<input id="emirates_id_' + i + '" name="emirates_id_' + i + '" class="input-text" type="text" required="required"/>' +
            '<label class="label" for="emirates_id">Emirates ID</label>' +
            '</div>' +
            '<div class="form-field col-lg-6">' +
            '<input id="passport_validity' + i + '" name="passport_validity_' + i + '" class="input-text" type="date" required="required"/>' +
            '<label class="label" for="passport_validity">Passport Validity</label>' +
            '</div>' +
            '<div class="form-field col-lg-6">' +
            '<input id="visa_validity_' + i + '" name="visa_validity_' + i + '" class="input-text" type="date" required="required"/>' +
            '<label class="label" for="visa_validity">Visa Validity</label>' +
            '</div>' +
            '<div class="form-field col-lg-6">' +
            '<select class="input-text" style="background: none;"' + ' name="marital_status_' + i + '" id="marital_status_' + i + '" required="required">' +
            '<option></option>' +
            '<option value="single">Single</option>' +
            '<option value="family">Family</option>' +
            '</select>' +
            '<label class="label" for="marital_status">Marital Status</label>' +
            '</div>' +
            '<hr/>' +
            '</div>' + '</div>'
        );

        div.append($form);
        $('#dependent_no').val(i);

    });

    $("#is_agree_div").hide();
    $('#marital_status').on('change', function() {
        var status = $("#marital_status option:selected").attr("value");
        if (status == "married") {
            $("#is_agree_div").show();
        } else {
            $("#is_agree_div").hide();
            $("#is_agree_checkbox").prop("checked", false);
        }
    }).change();

    //    $("#is_agree_div").hide();
    //    $('#is_spouse').on('change', function() {
    //            var status = $(this).val(); // Get the value of the select field
    //            console.log(status,"STATUSsss")
    //            if(status == "true"){ // Check if status is true
    //                $("#is_agree_div").show();
    //            }else{
    //                $("#is_agree_div").hide();
    //            }
    //        }).change();


    $("#is_parents_div").hide();
    $('#marital_status').on('change', function() {
        var status = $("#marital_status option:selected").attr("value");
        if (status == "single") {
            $("#is_parents_div").show();
        } else {
            $("#is_parents_div").hide();
        }
    }).change();

    //    Image Upload Correct
    //Commented on oct30
    //    const photoInput = document.getElementById('photo');
    //    const previewImg = document.getElementById('avatar-preview');
    //
    //    photoInput.addEventListener('change', () => {
    //      const file = photoInput.files[0];
    //      const reader = new FileReader();
    //
    //      reader.addEventListener('load', () => {
    //        previewImg.src = reader.result;
    //      }, false);
    //
    //      if (file) {
    //        reader.readAsDataURL(file);
    //      }
    //    });
    //Commented on oct30

});