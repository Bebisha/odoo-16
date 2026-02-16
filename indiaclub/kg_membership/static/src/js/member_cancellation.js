odoo.define('kg_membership.member_cancellation', function(require) {
    'use strict';
    var core = require('web.core');
    var rpc = require('web.rpc');
    var session = require('web.session');
    var ajax = require('web.ajax');
    var _t = core._t;
    $(document).ready(function() {
        $(document).on("change", "#partner_id_cancel", function() {
            var partner = document.getElementById("partner_id_cancel").value;
            rpc.query({
                model: 'membership.cancellation',
                method: 'get_website_values',
                args: [partner],
            }).then(function(result) {
                console.log("result", result)
                category_id_cancel.value = result['membership_category'];
                date_joined.value = result['date_joined'];
                date_expiry.value = result['expiry_date'];
                membership_no.value = result['membership_no'];

            });
        });
    });
});