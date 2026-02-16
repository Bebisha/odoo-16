odoo.define('kg_booking.court_booking', function(require) {
    'use strict';
    var core = require('web.core');
    var rpc = require('web.rpc');
    var session = require('web.session');
    var ajax = require('web.ajax');
    var _t = core._t;
//    console.log("Court Booking")
    $(document).ready(function() {
        $(document).on("change", "#member_id", function() {
            var val = document.getElementById("member_id").value;
            rpc.query({
                model: 'member.approval',
                method: 'get_website_values',
                args: [val],
            }).then(function(result) {
                console.log("result", result)
                email.value = result['email'];
                membership_no.value = result['membership_no'];

            });
        });

        $(document).on("change", "#slot_id", function() {

            var slot = document.getElementById("slot_id").value;
            console.log("Courtttttttttttttttttttttttttttttttttttttttttt",slot)
            var dt1 = document.getElementById("date_from").value;
            var dateFirst = new Date(dt1);
            console.log("datee",dt1)
            var dt2 = document.getElementById("date_to").value;
            console.log("datee2",dt2)
            rpc.query({
                model: 'member.approval',
                method: 'website_get_datetime',
                args: [slot,dt1,dt2],
            }).then(function(result) {
                console.log("result", result)
                datetime_from.value = result['date1'];
                datetime_to.value = result['date2'];

            });
        });

//        $( document ).ready(function() {
//        $(document).on("change", "#sports_activity", function (){
//                    var member = document.getElementById("sports_activity").value;
//                    console.log("mmmmm")
//		        rpc.query({
//                        model:'membership.renewal',
//                        method: 'get_values_for_website',
//                        args: [member],
//                        }).then(function (result) {
//                            membership_no.value =result['membership_no'];
//                            prev_membership_no.value =result['membership_no'];
//                            prev_category_id.value =result['membership_category'];
//                         });
//                         });


//        $(document).on("change", "#sports_activity", function() {
//        console.log("hggggggggggggggggggggggggggggg")
//            var activity = document.getElementById("sports_activity").value;
//            console.log("MMMMMMMMMMMMMMMMMMMMMMMMMMM",activity)
//            rpc.query({
//                model: 'member.approval',
//                method: 'website_get_court',
//                args: [activity],
//            }).then(function(result) {
//                console.log("result", result)
//                court_id.value = result['court_id'];
////                datetime_to.value = result['date2'];
//
//            });
//        });
    });
});