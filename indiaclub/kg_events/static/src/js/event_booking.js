odoo.define('kg_events.event_booking', function(require) {
    'use strict';
    var core = require('web.core');
    var rpc = require('web.rpc');
    var session = require('web.session');
    var ajax = require('web.ajax');
    var _t = core._t;

//    $(document).ready(function () {
//        // Separate values by commas and update the hidden input
//        function updateHiddenInput() {
//            var hallInput = $('#hall_ids');
//            var hiddenInput = $('#hidden_hall_ids');
//            var values = hallInput.val().split(',').map(function (item) {
//                return item.trim();
//            });
//            hiddenInput.val(JSON.stringify(values));
//        }
//
//        // Attach an event handler to the text input
//        $('#hall_ids').on('input', function () {
//            updateHiddenInput();
//        });
//
//        // Optionally, trigger the update when the form is submitted
//        $('form').on('submit', function () {
//            updateHiddenInput();
//        });
//    });
function formatDate(date) {

    return date.toISOString().split('T')[0];
}

function formatTime(date) {
    return date.toLocaleTimeString('UTC', { hour12: false });
}


    $(document).ready(function() {
    $(document).on("click", "#event_venue_booking_submit", function() {
        var termsCheckbox = document.getElementById("checkbox");
        if(termsCheckbox){

        if (!termsCheckbox.checked) {
            alert("Please read and accept the terms and conditions before submitting the form.");
            return false; // Prevent form submission
        }
}
        return true;
    });
    $(document).on("click", "#event_booking_submit", function() {
        var termsCheckbox = document.getElementById("checkbox");
        if(termsCheckbox){

        if (!termsCheckbox.checked) {
            alert("Please read and accept the terms and conditions before submitting the form.");
            return false; // Prevent form submission
        }
}
        return true;
    });
    $(document).on("click", "#event_venue_booking_submit", function() {
        var dtString = document.getElementById("date_begin").value;
        var dt = new Date(dtString);
        var datString = document.getElementById("date_end").value;
        var dat = new Date(datString);
        var lunchChecked = document.getElementById("lunch").checked;
        var dinnerChecked = document.getElementById("dinner").checked;
        var hallIds = [];

    // Get selected hall IDs
    $("input[name='hall_ids']:checked").each(function() {
        hallIds.push(parseInt($(this).val()));
    });
            console.log("hallIds",hallIds)



        if(dtString && datString){
        var dtFormatted = formatDate(dt) + ' ' + formatTime(dt);
        var datFormatted = formatDate(dat) + ' ' + formatTime(dat)
        }
        else{
        alert("Both start and end dates are required")
        }

        rpc.query({
                model: 'event.event',
                method: 'get_event_bookings_portal',
                args: [dtFormatted, datFormatted,lunchChecked,dinnerChecked,hallIds],
            }).then(function(result) {
                console.log("result", result)
                if(result)
                {
                alert("There is already an event booked or confirmed during this time!.");
                document.getElementById("date_begin").value = "";
                document.getElementById("date_end").value = "";
                return false;
                }
            });
    });
    $(document).on("click", "#event_booking_submit", function() {
        var dtString = document.getElementById("date_begin").value;
        var dt = new Date(dtString);
        var datString = document.getElementById("date_end").value;
        var dat = new Date(datString);
        if(dtString && datString){
        var dtFormatted = formatDate(dt) + ' ' + formatTime(dt);
        var datFormatted = formatDate(dat) + ' ' + formatTime(dat)
        }
        else{
        alert("Both start and end dates are required")
        }

        rpc.query({
                model: 'event.event',
                method: 'get_event_bookings_portal',
        args: [dtFormatted, datFormatted],
            }).then(function(result) {
                console.log("result", result)
                if(result)
                {
                alert("There is already an event booked or confirmed during this time.");
                document.getElementById("date_begin").value = "";
                document.getElementById("date_end").value = "";
                return;
                }
            });
    });

        $(document).on("change", "#event_type", function() {
            var type = document.getElementById("event_type").value;
            rpc.query({
                model: 'kg.events.bookings',
                method: 'get_website_values',
                args: [type],
            }).then(function(result) {
                console.log("result", result)
                preference_id.value = result['preference'];

            });
        });

        $(document).on("change", 'input[name="hall_ids"]', function() {
            var selectedHallIds = $('input[name="hall_ids"]:checked').map(function() {
            return $(this).val();
            }).get();

            var pax_no = document.getElementById("pax").value;
            rpc.query({
                model: 'event.event',
                method: 'get_halls_allowed_pax',
                args: [selectedHallIds],
            }).then(function(result) {
              if (result && result['max_allowed'] !== undefined) {
                if (result['max_allowed'] < pax_no) {
                        alert("Pax allowed for this hall(s) is " + result['max_allowed']);
                        document.getElementById("pax").value = "";
                        }
                    }

            });
        });


    });
});