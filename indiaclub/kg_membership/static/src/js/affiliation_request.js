odoo.define('kg_membership.affiliation_request', function(require) {
    'use strict';
    var core = require('web.core');
    var rpc = require('web.rpc');
    var session = require('web.session');
    var ajax = require('web.ajax');
    var _t = core._t;
    $(document).ready(function() {
//        $(document).on("change", "#membership_no", function() {
//            var partner = document.getElementById("membership_no").value;
//            rpc.query({
//                model: 'affiliation.request',
//                method: 'get_membership_detail',
//                args: [partner],
//            }).then(function(result) {
//            console.log("resultqq",result)
//                partner_id_affiliation.value = result['partner_id_affiliation'];
//                partner_name.value = result['partner_name'];
//                console.log("partner_id_affiliation",partner_name,partner_id_affiliation)
//
//            });
//        });

$(document).on("change", "#country_id", function() {
    var country = document.getElementById("country_id").value;
    var stateDropdown = document.getElementById("state_id_kg");
    // Clear state dropdown
    stateDropdown.innerHTML = '';
    // Populate state dropdown with a placeholder option
    var placeholderOption = document.createElement("option");
    placeholderOption.value = '';
    placeholderOption.text = 'Select State';
    stateDropdown.appendChild(placeholderOption);
    // Make RPC call to get states
    rpc.query({
        model: 'affiliation.request',
        method: 'get_states',
        args: [country],
    }).then(function(states) {
        // Populate state dropdown with fetched states
        states.forEach(function(state) {
            var option = document.createElement("option");
            option.value = state.id;
            option.text = state.name;
            stateDropdown.appendChild(option);
        });
    });
});
$(document).on("change", "#state_id_kg", function() {
    var state = document.getElementById("state_id_kg").value;
    var cityDropdown = document.getElementById("city_id");
    // Clear state dropdown
    cityDropdown.innerHTML = '';
    // Populate state dropdown with a placeholder option
    var placeholderOption = document.createElement("option");
    placeholderOption.value = '';
    placeholderOption.text = 'Select City';
    cityDropdown.appendChild(placeholderOption);
    // Make RPC call to get states
    rpc.query({
        model: 'affiliation.request',
        method: 'get_city',
        args: [state],
    }).then(function(cities) {
        // Populate state dropdown with fetched states
        cities.forEach(function(city) {
            var option = document.createElement("option");
            option.value = city.id;
            option.text = city.name;
            cityDropdown.appendChild(option);
        });
    });
});







$(document).on("change", "#country_id, #state_id_kg, #city_id", function() {
    var country = document.getElementById("country_id").value;
    var state = document.getElementById("state_id_kg").value;
    var city = document.getElementById("city_id").value;

    rpc.query({
        model: 'affiliation.request',
        method: 'get_clubs',
        args: [country, state, city], // Pass city as well
    }).then(function(clubs) {
        var clubDropdown = document.getElementById("club_id");
        // Clear existing options
        clubDropdown.innerHTML = '';
        // Populate club dropdown with fetched clubs
        clubs.forEach(function(club) {
            var option = document.createElement("option");
            option.value = club.id;
            option.text = club.name;
            clubDropdown.appendChild(option);
        });
    });
});

$(document).ready(function() {
    // Make an AJAX request to fetch the current user's ID
    odoo.define('kg_membership.get_current_user_id', function (require) {
        "use strict";

        var ajax = require('web.ajax');

        ajax.rpc('/web/session/get_session_info', {}).then(function (session_info) {
            // Get the user ID from the session information
            var partnerId = session_info.partner_id;
            console.log(partnerId, 'llllllllllllllllllllllllllll')

            // Make an RPC call to fetch the partner data
            rpc.query({
                model: 'res.partner',
                method: 'get_default_member_no',
                args: [partnerId], // Pass partnerId as argument
            }).then(function (partner_data) {
                console.log('Partner Data:', partner_data); // Log partner data to console

                // Check if partner data is valid
                if (partner_data) {
                    // Set the value of the input field with name 'membership_no'
                    var membershipNoField = document.querySelector('input[name="membership_no"]');
                    if (membershipNoField && !membershipNoField.value) {
                        membershipNoField.value = partner_data.membership_no;
                    }

                    // Set the value of the input field with name 'partner_name'
                    var partnerNameField = document.querySelector('input[name="partner_name"]');
                    if (partnerNameField && !partnerNameField.value) {
                        partnerNameField.value = partner_data.partner_name;
                    }

                    // Set the value of the input field with name 'partner_id'
                    var partnerIdField = document.querySelector('input[name="partner_id"]');
                    if (partnerIdField && !partnerIdField.value) {
                        partnerIdField.value = partner_data.partner_id;
                    }
                }
            });
        });
    });
});





            $(document).on("change", "#date_begin", function() {
                var dateField = document.getElementById("date_begin").value;
                var enteredDate = new Date(dateField);
                var today = new Date();

                // Set the time of today's date to midnight to compare dates without considering time
                today.setHours(0, 0, 0, 0);

                if (enteredDate < today) {
                    alert("Start Date cannot be in the Past.");
                    document.getElementById("date_begin").value = "";
                }
                                            });

             $(document).on("change", "#date_end", function() {
                    var dateField = document.getElementById("date_end").value;
                    var dateField1 = document.getElementById("date_begin").value;
                    var enteredDate = new Date(dateField);
                    var enteredDate1 = new Date(dateField1);
                    var today = new Date();
                     if (enteredDate < enteredDate1) {
                        alert("End Date cannot be less than Start date.");
                        document.getElementById("date_end").value = "";
                    }
                    else if (enteredDate < today) {
                        alert("End Date cannot be in the Past.");
                        document.getElementById("date_end").value = "";
                    }
                    });


    });
});
