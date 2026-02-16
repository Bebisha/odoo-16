odoo.define('kg_events.date_validation', function(require) {
    'use strict';
    var core = require('web.core');
    var rpc = require('web.rpc');
    var session = require('web.session');
    var ajax = require('web.ajax');
    var _t = core._t;

$(document).ready(function() {
    var today = new Date();
    var formattedDate = formatDate(today);
    var formattedTime = formatTime(today);

    // Set the minimum attribute for datetime-local input
    $("#date_begin").attr("min", formattedDate + "T" + formattedTime);
    $("#date_end").attr("min", formattedDate + "T" + formattedTime);
});

function formatDate(date) {
    var year = date.getFullYear();
    var month = (date.getMonth() + 1).toString().padStart(2, '0');
    var day = date.getDate().toString().padStart(2, '0');
    return `${year}-${month}-${day}`;
}

function formatTime(date) {
    var hours = date.getHours().toString().padStart(2, '0');
    var minutes = date.getMinutes().toString().padStart(2, '0');
    return `${hours}:${minutes}`;
}


//    $(document).ready(function(){
//    var elem = document.getElementById("date_begin")
//    var iso = new Date().toISOString();
//    var minDate = iso.substring(0,iso.length-1);
//    elem.value = minDate
//    elem.min = minDate
//    var end_elem = document.getElementById("date_end")
//    var end_elem_iso = new Date().toISOString();
//    var end_elem_minDate = end_elem_iso.substring(0,end_elem_iso.length-1);
//    end_elem.value = end_elem_minDate
//    end_elem.min = end_elem_minDate
//});


//            $(document).on("change", "#date_end", function() {
//                    console.log("event validationnnnnnnnnnnnnnn2")
//                    var date_endField = document.getElementById("date_end").value;
//                    var enteredDate = new Date(date_endField);
//                    var today = new Date();
//                    if (enteredDate < today) {
//                        alert("Event End Date cannot be in the Past.");
//                        document.getElementById("date_end").value = "";
//                    }
//                    });
            $(document).on("click", "#event_venue_booking_submit", function(ev) {
                    console.log("event validationnnnnnnnnnnnnnn3")
                    var dateField = document.getElementById("date_begin");
                    var date_endField = document.getElementById("date_end");
                    if (!dateField || !date_endField){
                    ev.preventDefault();
                    alert("Date fields are mandatory");}
                    var startDate = new Date(dateField);
                    var endDate = new Date(date_endField);

                    if (startDate && endDate){
                        if (startDate > endDate  ) {
                            alert("The Event end date cannot be earlier than the beginning date.");
                            return false                      }
                    }else {
                        alert("Both start date and end date are required.");
                           }

                    });
//
//
//
//
//
//      });
           });