
odoo.define('kg_membership.date_validation', function(require) {
    'use strict';
    var core = require('web.core');
    var rpc = require('web.rpc');
    var session = require('web.session');
    var ajax = require('web.ajax');
    var _t = core._t;

$(document).ready(function() {
    $("input[type='file']").change(function(e) {
        var photo = e.target.files[0].name;
        $(this).next('.custom-file-label').html(photo);
    });
});
 $(document).ready(function() {
        $('#image-upload').on('change', function(e) {
            var file = e.target.files[0];
            var reader = new FileReader();
            reader.onload = function(e) {
                $('#image-preview').html('<img src="' + e.target.result + '" class="img-fluid" />');
            };
            reader.readAsDataURL(file);
        });
    });

    $(document).ready(function() {
                 $(document).on("change", "#membership_type", function() {
                    var mem_type = document.getElementById("membership_type").value;
                    console.log("mem",mem_type.name)
                    rpc.query({
                    model: 'member.registration',
                    method: 'check_country_website',
                    args: [mem_type],
                }).then(function(result) {
                    console.log("result", result)
                    if (result) {
                    alert("You are not eligible for Country Membership,it is required that you reside in the same country as the company's location.");
                    document.getElementById("membership_type").value = "";}
                    });
                    });


        $('#add_document').on('click', function(ev){
        const div = $('.document_details');
        var i = $('.document_details')[0].children.length+1;
        var $form = $(
            '<div class="form-field col-lg-12 row child_details">'+
                '<div class="col-lg-12">'+
                    '<label class="label" for="name">Document '+i+'</label>'+
                '</div>'+
                '<div class="form-field col-lg-6 ">'+
                    '<input t-att-id="d_first_name_'+i+'" name="d_first_name_'+i+'" class="input-text" type="text" required="required"/>'+
                    '<label class="label" for="children_1">Name</label>'+
                '</div>'+
                '<div class="form-field col-lg-6">'+
                    '<input id="d_last_name'+i+'" name="d_last_name_'+i+'" class="input-text" type="text" required="required"/>'+
                    '<label class="label" for="name">Last Name</label>'+
                '</div>'+
                '<div class="form-field col-lg-6">'+
                    '<input id="d_dob'+i+'" name="d_dob_'+i+'" class="input-text" type="date"/>'+
                    '<label class="label" for="d_dob">Date of Birth</label>'+
                '</div>'+
                '<div class="form-field col-lg-6">'+
                    '<select class="input-text" name="dependent_type_'+i+'" style="background: none;" required="required">'+
                        '<option value=""></option>'+
                        '<option value="wife">Wife</option>'+
                        '<option value="husband">Husband</option>'+
                        '<option value="father">Father</option>'+
                        '<option value="mother">Mother</option>'+
                        '<option value="son">Son</option>'+
                        '<option value="daughter">Daughter</option>'+
                        '<option value="mother_in_law">Mother in Law</option>'+
                        '<option value="father_in_law">Father in Law</option>'+
                        '<option value="driver">Driver</option>'+
                        '<option value="maid">Maid</option>'+
                        '<option value="supplementary">Supplementary</option>'+
                        '<option value="step_mother">Step Mother</option>'+
                        '<option value="step_daughter">Step Daughter</option>'+
                        '<option value="step_son">Step Son</option>'+
                        '<option value="father_spouse">Father Spouse</option>'+
                    '</select>'+
                    '<label class="label" for="dependent_type">Dependent Type</label>'+
                '</div>'+
                '<div class="form-field col-lg-6">'+
                    '<select class="input-text" name="d_gender_'+i+'" style="background: none;">'+
                        '<option value="male">Male</option>'+
                        '<option value="female">Female</option>'+
                    '</select>'+
                    '<label class="label" for="d_gender">Gender</label>'+
                '</div>'+
                '<div class="form-field col-lg-6">'+
                    '<input type="file" name="d_photo_'+i+'" class="form-control" accept="image/*" id="d_photo'+i+'"/>'+
                    '<label class="label file-label" for="d_photo">Photo</label>'+
                '</div>'+
                '<div class="form-field col-lg-6 ">'+
                    '<input type="file" name="d_certificate_'+i+'" class="form-control" accept="application/pdf" id="d_certificate'+i+'"/>'+
                    '<label class="label file-label" for="d_certificate">Birth/Passport Copy/Civil ID </label>'+
                '</div>'+
                '<div class="form-field col-lg-6 ">'+
                    '<input type="file" name="d_certificate_2_'+i+'" class="form-control" accept="application/pdf" id="d_certificate_2'+i+'"/>'+
                    '<label class="label file-label" for="d_certificate_2">Birth/Passport Copy/Civil ID(2) </label>'+
                '</div>'+
                '<hr/>'+
            '</div>'
        );
        div.append($form);
        $('#document_no').val(i);
    });





//  $(document).ready(function() {
//  $('.member_registration_table_doc').on('change', 'select[name="document_type"]', function() {
//    let document_type = $(this).val();
//    console.log("document type==",document_type)
//    let row = $(this).closest('tr');
//    console.log("rowww",expiry_date)
//    console.log(JSON.stringify({ document_type: document_type }))
//    $.ajax({
//          url: '/my_controller/check_mandatory',
//          type: 'POST',
//          dataType: 'json',
//          data: JSON.stringify({ document_type: document_type }),
//          contentType: 'application/json',
//
//      success: function(response) {
//      console.log("resp",response)
//        if (response['result'] === true) {
//        let ex = row.find('input[name="expiry_date"]').val();
//              console.log("resp",ex)
//
//          row.find('input[name="expiry_date"]').attr('required', true);
//          if (!ex){
//          alert("Enter expiry date");
//           event.preventDefault();
//          }
//        row.closest('form')[0].reportValidity();
//        } else {
//        console.log("elseeeeeeeeee")
//          row.find('input[name="expiry_date"]').removeAttr('required');
//        }
//      },
//      error: function(jqXHR, textStatus, errorThrown) {
//        console.error('Error:', errorThrown);
//      }
//    });
//  });
//});



//             $(document).ready(function() {
//                 $(document).on("change", "#document_type", function() {
//                    var doc_type = document.getElementById("document_type").value;
//                    console.log("doc",doc_type)
//                    rpc.query({
//                    model: 'member.registration',
//                    method: 'check_mandatory',
//                    args: [doc_type],
//                }).then(function(result) {
//                    console.log("result", result)
//
////                    var expiry_date = document.getElementById("expiry_date");
//
////                    if (!result){
////                    document.getElementById("expiry_date").value = "";}
//
//                  if (result) {
//                document.getElementById("expiry_date").setAttribute("required", "");
//            } else {
//                document.getElementById("expiry_date").removeAttribute("required");
//            }
//                    });
//                    });
//                    });

//    $(document).ready(function() {
//    $(document).on("change", "#country_id", function() {
//        var country = document.getElementById("country_id").value;
//        rpc.query({
//            model: 'member.registration',
//            method: 'check_state_website',
//            args: [country],
//        }).then(function(result) {
//            console.log("result", result)
//            state_id.value = result
//            var state_id = document.getElementById("state_id");
//            state_id.innerHTML = "";
//            for (var i = 0; i < result.length; i++) {
//                var option = document.createElement("option");
//                option.value = result[i];
//                option.text = result[i];
//                state_id.add(option);
//                console.log("state_id=",state_id)
//            }
//        });
//    });
//});

                $(document).on("change", "#passport_validity", function() {
                    console.log("validationnnnnnnnnnnnnnn")
                    var dateField = document.getElementById("passport_validity").value;
                    var enteredDate = new Date(dateField);
                    var today = new Date();
                    if (enteredDate < today) {
                        alert("Passport Validity Date cannot be in the Past.");
                        document.getElementById("passport_validity").value = "";
                    }
                    });
                    $(document).on("change", "#visa_validity", function() {
                    console.log("validationnnnnnnnnnnnnnn")
                    var dateField = document.getElementById("visa_validity").value;
                    var enteredDate = new Date(dateField);
                    var today = new Date();
                    if (enteredDate < today) {
                        alert("Visa Validity Date cannot be in the Past.");
                        document.getElementById("visa_validity").value = "";
                    }
                    });
                    $(document).on("change", "#card_expiry", function() {
                    console.log("validationnnnnnnnnnnnnnn")
                    var dateField = document.getElementById("card_expiry").value;
                    var enteredDate = new Date(dateField);
                    var today = new Date();
                    if (enteredDate < today) {
                        alert("Card Expiry Date cannot be in the Past.");
                        document.getElementById("card_expiry").value = "";
                    }
                    });
                    $(document).on("change", "#dob", function() {
                    var dateField = document.getElementById("dob").value;
                    var enteredDate = new Date(dateField);
                    var today = new Date();
                    if (enteredDate > today) {
                        alert("Date of Birth cannot be in the Future.");
                        document.getElementById("dob").value = "";
                    }
                    });

                    $(document).on("change", "#email", function() {
                    var email = document.getElementById("email").value;
                    var regex = /^[_a-z0-9-]+(\.[_a-z0-9-]+)*@[a-z0-9-]+(\.[a-z0-9-]+)*(\.[a-z]{2,4})$/;

                    if (!regex.test(email)) {
                        alert("Invalid email format. Please enter a valid email address.");
                        document.getElementById("email").value = "";
                    }

                    });

//                    $(document).on("change", "#dependent_type", function() {
//                    console.log("dep validationnnnnnnnnnnnnnn")
//                    var depField = document.getElementById("dependent_type").value;
//                    var dobField = document.getElementById("dob").value;
//                    var maritalField = document.getElementById("marital_status").value;
//                    var enteredDate = new Date(dobField);
//                    var currentDate = new Date();
//                    var ageInMilliseconds = currentDate - enteredDate;
//                    var millisecondsPerYear = 1000 * 60 * 60 * 24 * 365.25; // accounting for leap years
//                    var age = Math.floor(ageInMilliseconds / millisecondsPerYear);
//                    console.log("Age:", age);
//                    if (age > 26 && depField === 'son')
//                     {
//                        alert("You cannot add a dependent(Male) whose age is above 26");
//                        document.getElementById("dependent_type").value = "";
//                    }
//                    if (age > 21 && depField === 'daughter' && maritalField === 'married')
//                    {
//                    alert("You cannot add a dependent(Female) whose age is above 21 and married");
//                        document.getElementById("dependent_type").value = "";
//                    }
//                    if (age_yrs < 60 && self.dependent_type === 'father' || self.dependent_type === 'mother')
//                     {
//                    alert("You cannot add a dependent(Parent) whose age is below 60");
//                        document.getElementById("dependent_type").value = "";
//                    }
//                    });

//
//                $(document).ready(function() {
//                  var phoneField = $("input[name='tel_no']");
//
//                  if (phoneField.length > 0) {
//                    phoneField.each(function() {
//                      var phoneNumber = $(this).val();
//
//                      // Check if the phone number is empty or does not start with "+971"
//                      if (!phoneNumber || !phoneNumber.startsWith("+971")) {
//                        $(this).val("+971");
//                      }
//                    });
//                  } else {
//                    // Set the default value as "+971" if the phone field is not found
//                    var defaultPhoneNumber = "+971";
//                    $("<input>").attr({
//                      type: "text",
//                      name: "tel_no",
//                      value: defaultPhoneNumber
//                    }).appendTo("form"); // Replace "form" with the appropriate selector for your form
//                  }
//
//                  phoneField.on("change", function() {
//                    var phoneNumber = $(this).val();
//                    var regex = /^\+971\d{9}$/;
//
//                    if (!regex.test(phoneNumber)) {
//                      alert("Invalid mobile number, enter your 9 digit mobile number after code!");
//                      $(this).val("+971");
//                    }
//                  });
//                });
//test code
        $(document).ready(function() {
            var phoneField = $("#tel_no");

            if (phoneField.length > 0) {
                phoneField.each(function() {
                    var phoneNumber = $(this).val();
                    var regex = /^\+971\d{9}$/;

                    if (!phoneNumber.startsWith("+971")) {
                        $(this).val("+971" + phoneNumber);
                    }
                });

                phoneField.on("change", function() {
                    var phoneNumber = $(this).val();
                    var regex = /^\+971\d{9}$/;

                    if (!regex.test(phoneNumber)) {
                        alert("Invalid mobile number. Please enter a valid UAE mobile number starting with +971 followed by 9 digits.");
                        $(this).val("+971"); // Clear the input if invalid
                    }
                });
            }
        });
//        test code end
//original code
//             $(document).ready(function() {
//                  var phoneField = $("input[name='tel_no']");
//
//                  if (phoneField.length > 0) {
//                    phoneField.each(function() {
//                      var phoneNumber = $(this).val();
//                      var regex = /^\+971\d{9}$/;
//                      var isModified = localStorage.getItem('phoneModified');
//
//                      // Check if the phone number already has the "+971" prefix or if it has been modified
//                      if (!regex.test(phoneNumber) && !isModified) {
//                        $(this).val("+971" + phoneNumber);
//                        localStorage.setItem('phoneModified', true);
//                      }
//                    });
//                  }
//
//                  phoneField.on("change", function() {
//                    var phoneNumber = $(this).val();
//                    var regex = /^\+971\d{9}$/;
//
//                    if (!regex.test(phoneNumber)) {
//                      alert("Invalid mobile number, enter your 9 digit mobile number after code!");
//                      $(this).val("+971");
//                    }
//                  });
//                });
//original code end

//                    $(document).on("change", "#photo", function() {
//                    console.log("validationnnnnnnnnnnnnnn")
//                     var input = event.target;
//                      var preview = document.getElementById('preview');
//
//                      if (input.files && input.files[0]) {
//                        var reader = new FileReader();
//                        reader.onload = function(e) {
//                          preview.src = e.target.result;
//                          preview.style.display = 'block';
//                        }
//                        reader.readAsDataURL(input.files[0]);
//                      }
//                      });



  $(document).ready(function() {
    // Image preview
    function readURL(input) {
        if (input.files && input.files[0]) {
            var reader = new FileReader();

            reader.onload = function(e) {
                $('#avatar-preview').attr('src', e.target.result);
            }

            reader.readAsDataURL(input.files[0]);
        }
    }

    $("#photo").change(function() {
        readURL(this);
    });
});

//              function onPhotoChanged() {
//                var photo = document.getElementById("photo");
//                if (photo.files && photo.files[0]) {
//                    var reader = new FileReader();
//                    reader.onload = function(e) {
//                        var image = document.querySelector('#photo_preview');
//                        image.src = e.target.result;
//                        image.style.display = "block";
//                    };
//                    reader.readAsDataURL(photo.files[0]);
//                }
//            }



//                    $(document).on("change", "#member_name", function (){
//                        var member_name = document.getElementById("member_name").value;
//                        rpc.query({
//                         model  : 'member.registration',
//                         method : 'check_member_name',
//                         args: [member_name],
//                    }).then(function (result) {
//                        document.getElementById('training_type').value = result['input_training_type'];
//                        total_amount.value = result['total_amount'];
//            });
//         });


              });
           });