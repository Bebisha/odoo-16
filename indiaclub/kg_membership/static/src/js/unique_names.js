odoo.define('kg_membership.name_unique', function(require) {
    'use strict';
    var core = require('web.core');
    var rpc = require('web.rpc');
    var session = require('web.session');
    var ajax = require('web.ajax');
    var _t = core._t;
    $(document).ready(function() {
        $(document).on("change", "#surname", function() {
            var partner = document.getElementById("member_name").value;
            var sur_name = document.getElementById("surname").value
            rpc.query({
                model: 'member.registration',
                method: 'check_name',
                args: [partner,sur_name],
            }).then(function(result) {
                console.log("RESULTTTTTTTTTTTTTTTTT", result)
                if (result) {
                alert("This name already exists!");
                document.getElementById("surname").value = "";}


            });
        });
        $(document).on("change", "#passport_no", function() {
            var pp_no = document.getElementById("passport_no").value;
            rpc.query({
                model: 'member.registration',
                method: 'check_passport_no',
                args: [pp_no],
            }).then(function(result) {
                console.log("result", result)
                if (result) {
                alert("This Passport Number already exists!");
                document.getElementById("passport_no").value = "";}


            });
        });

        $(document).on("change", "#emirates_id", function() {
            var e_id = document.getElementById("emirates_id").value;
            rpc.query({
                model: 'member.registration',
                method: 'check_emirates_id',
                args: [e_id],
            }).then(function(result) {
                console.log("result", result)
                if (result) {
                alert("This Emirates ID already exists!");
                document.getElementById("emirates_id").value = "";}

            });
        });


    });
});