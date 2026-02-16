odoo.define('kg_booking_portal.court_booking_availability_form', function(require){
    "use strict";
    var publicWidget = require('web.public.widget');
    var core = require('web.core');
    var ajax = require('web.ajax');
    var rpc = require('web.rpc');
    const Dialog = require('web.Dialog');
    var _t = core._t;

    publicWidget.registry.courtAvailabilityForm = publicWidget.Widget.extend({
        selector: '#court_booking_availability_form',
        events: {
               'click .ts-available': '_gotoBooking',
        },

         _gotoBooking: function (ev) {
            var $current = $(ev.currentTarget);
            var $court_node = $("input[name=court_selected]")
            var $slot_node = $("input[name=slot_selected]")
            var court = $current.data('court-id')
            var slot = $current.data('slot-id')
            $court_node.val(court)
            $slot_node.val(slot)
            $('.court-submit').submit()
        },



    });

});