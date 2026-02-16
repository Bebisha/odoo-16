odoo.define('kg_membership.guest_registration', function(require) {
    'use strict';
    var core = require('web.core');
    var rpc = require('web.rpc');
    var session = require('web.session');
    var ajax = require('web.ajax');
    var _t = core._t;



//    $(document).ready(function () {
//    $("#guest_booking_submit").click(function () {
//        if ('{{ submitted_successfully }}' === 'True') {
//                // Show thank you pop-up
//                alert('Thank you for your submission!');
//
//                // Redirect to the same URL
//                window.location.href = '/guest/form/submit';
//            }
//        });
//    });


    $(document).ready(function() {

    var entryField = $("#entry");
    var eventDiv = $("#event");
    var sportsDiv = $("#sports");
    var partyDiv = $("#party");
    var visitorDiv = $("#visitor");
    var mncDiv = $("#mnc");
    var memberDiv = $("#member");
    var mnoDiv = $("#mem_no");
    var companyDiv = $("#v_company");
    var hallsDiv = $("#halls");
    var minusDiv = $("#halls");
    // Initially hide both divs
     eventDiv.hide();
    sportsDiv.hide();
    partyDiv.hide();
    visitorDiv.hide();
    mncDiv.hide();
    companyDiv.hide();
    hallsDiv.hide();




    // Show/hide divs based on selection
    entryField.on("change", function() {
        var selectedValue = entryField.val();
        console.log("selectedValue",selectedValue)
        if (selectedValue === "event") {
            eventDiv.show();
            hallsDiv.show();
            sportsDiv.hide();
            partyDiv.hide();
             visitorDiv.hide();
            mncDiv.hide();
            memberDiv.show();
            mnoDiv.show();
            companyDiv.hide();
        }else if (selectedValue === "party") {
            partyDiv.show();
            hallsDiv.show();
            sportsDiv.hide();
            eventDiv.hide();
             visitorDiv.hide();
            mncDiv.hide();
            memberDiv.show();
            mnoDiv.show();
            companyDiv.hide();
        } else if (selectedValue === "sports") {
            eventDiv.hide();
            hallsDiv.hide();
            partyDiv.hide();
            sportsDiv.show();
             visitorDiv.hide();
            mncDiv.hide();
            memberDiv.show();
            mnoDiv.show();
            companyDiv.hide();
        } else if (selectedValue === "visitor") {
            eventDiv.hide();
            hallsDiv.hide();
            partyDiv.hide();
            sportsDiv.hide();
            visitorDiv.show();
            mncDiv.hide();
            memberDiv.hide();
            mnoDiv.hide();
            companyDiv.show();

            } else if (selectedValue === "mnc") {
            eventDiv.hide();
            hallsDiv.hide();
            partyDiv.hide();
            sportsDiv.hide();
            visitorDiv.hide();
            mncDiv.show();
            companyDiv.hide();
             memberDiv.show();
            mnoDiv.show();
        } else {
            eventDiv.hide();
            hallsDiv.hide();
            sportsDiv.hide();
            partyDiv.hide();
            visitorDiv.hide();
            mncDiv.hide();
            memberDiv.show();
            mnoDiv.show();
            companyDiv.hide();
        }
    });




        $(document).on("change", "#membership_no", function() {
            var num = document.getElementById("membership_no").value;
            $.ajax({
                type: "POST",
                url: "/check/guestname",
                data:JSON.stringify({ "num": num }),
                contentType: "application/json",
                dataType: "json",
                success: function(result) {
                    var result = result['result']
                    if (!result) {
                        alert("Membership number is not valid");
                        document.getElementById("membership_no").value = " ";
                        document.getElementById("partner_name").value = " ";
                        return;
                    } else {
                        document.getElementById("partner_id").value = result['member'];
                        document.getElementById("partner_name").value = result['member_name'];
                    }
                }
            });
        });

        $(document).on("change", "#entry_reason_id", function() {


            var event = document.getElementById("entry_reason_id").value;
            $.ajax({
                type: "POST",
                url: "/check/eventmember",
                data:JSON.stringify({ "event": event }),
                contentType: "application/json",
                dataType: "json",
                success: function(result) {
                console.log("result",result['result'])
                    var result = result['result']
                    if (result['member']) {
                        document.getElementById("partner_id").value = result['member'];
                        document.getElementById("partner_name").value = result['member_name'];
                        document.getElementById("membership_no").value = result['num'];
                        document.getElementById("hallls").value = result.halls_name;
}
                    else{
                        document.getElementById("partner_name").value = "";
                        document.getElementById("membership_no").value = "";
                        document.getElementById("hallls").value = result.halls_name;

                    }
                }
            });
        });




       $(document).on("change", "#entry_party_id", function() {

         var party = document.getElementById("entry_party_id").value;
            $.ajax({
                type: "POST",
                url: "/check/partymember",
                data:JSON.stringify({ "party": party }),
                contentType: "application/json",
                dataType: "json",
                success: function(result) {
                console.log("result",result['result'])
                    var result = result['result']
                    if (result['member']) {
                        document.getElementById("partner_id").value = result['member'];
                        document.getElementById("partner_name").value = result['member_name'];
                        document.getElementById("membership_no").value = result['num'];
                        document.getElementById("hallls").value = result.halls_name;

                    }
                    else{
                        document.getElementById("partner_name").value = "";
                        document.getElementById("membership_no").value = "";
                        document.getElementById("hallls").value = result.halls_name;

                    }
                }
            });
        });

 });/*end of ready function*/

//            var registrationDateInput = document.getElementById("registration_date");
//            if (registrationDateInput) {
//                var currentTimestamp = Date.now();
//                var currentDateTime = new Date(currentTimestamp).toISOString().slice(0, 16);
//                registrationDateInput.min = currentDateTime;
//            } else {
//                console.error("Registration date input element not found.");
//                return;
//            }

//             $(document).on("change", "#registration_date", function() {
//                    var dateField = document.getElementById("registration_date").value;
//                    var enteredDate = new Date(dateField);
//                    var today = new Date();
//                    if (enteredDate < today) {
//                        alert("Registration Date cannot be in the Past.");
//                        document.getElementById("registration_date").value = "";
//                    }
//                    });


        var guestCount = 2;

        $('#add_guest_button').click(function() {

            guestCount++;
            var guestField = '<div class="form-field col-lg-12 row child_details">'+
                '<div class="col-lg-12">'+
                '<label class="label" for="name_guest">Guest '+guestCount+'</label>'+
                '</div>'+
                '<div class="form-field col-lg-12 ">'+
                '<input t-att-id="guest_name'+guestCount+'" name="guest_name_'+guestCount+'" class="input-text" type="text" required="required"/>'+
                '<label class="label" for="guest_name">Guest '+guestCount+'</label>'+
                '</div>'+
//                '<div class="form-field col-lg-6">'+
//                '<input id="guest_id_proof'+guestCount+'" name="guest_id_proof_'+guestCount+'" class="input-text" type="text" required="required"/>'+
//                '<label class="label file-label" for="guest_id_proof">Emirates Id/Passport No/Po Box</label>'+
//                '</div></div>'
                '</div>'

            $('#guest_fields').append(guestField);
            $('#guest_no').val(guestCount);
        });

        $('#remove_guest_button').click(function(ev) {
            var $current = $(ev.currentTarget);
            var $extra_antenna_el = $current.parents('#guest_container_id').find('.child_details')
            var $last_el = $extra_antenna_el.last().remove()
            var antenna_count = $('#guest_container_id').find('.child_details')
            var el_count = antenna_count.length
            guestCount--;
            console.log("el_count",el_count)
            $('#guest_no').val(el_count);

        });


       $('#guest_booking_submit').click(function() {

      var guest1 = document.getElementById("guest_name1");
      var IdProof = document.getElementById("guest_id_proof").value;


        if (!guest1 || guest1.value.trim() === "") {
            alert("Guest1 Name cannot be empty. Please enter a name.");
            return;
        }
         else if (!IdProof)
         {
                 alert("Please enter Contact No/Emirates ID for Guest Details");
                 return;

         }
//             if (guestCount === 0)
//        {
//        alert("Please enter Guests!");
//        return;
//        }

 else
        {


            rpc.query({
                    model: 'guest.registration',
                    method: 'get_last_ref_number',
                }).then(function(result) {
                    console.log("result", result['lastRefNumber'])
                    if (result) {
                    alert("Your Registration is Success and your Reference Number is " + result['lastRefNumber']);
                    window.location.href = '/guest/form/submit';
                    }
                    });
        }


        });

});
