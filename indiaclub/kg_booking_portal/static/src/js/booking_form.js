odoo.define('kg_booking_portal.court_booking_form_submit', function(require){
    "use strict";
    var publicWidget = require('web.public.widget');
    var core = require('web.core');
    var ajax = require('web.ajax');
    var rpc = require('web.rpc');
    const Dialog = require('web.Dialog');
    var _t = core._t;

    publicWidget.registry.courtBookingForm = publicWidget.Widget.extend({
        selector: '#court_booking_form',
        events: {
               'click .show_timeslot_availability': '_showTimeslotAvailability',
               'click .data_activity': '_onclickDataAvailability',
        },

         _onclickDataAvailability: async function (ev) {
            var self = this;
            $('.data_activity').attr('style', 'border: none;');
            var element = $(ev.currentTarget).closest('.data_activity')
            activity_id.value = element.attr('data-activity')
            $(element).css({
            'border': '4px solid green',
  'border-radius': '50%'
            });
        },


        _showTimeslotAvailability: async function (ev) {
            console.log("_showTimeslotAvailability")
            ev.preventDefault();
            var self = this;
            var values = await self.DataSave();
            ajax.jsonRpc(
                '/court/show/availability', 'call', values
            ).then(function (json_data) {
                window.location.href = "/court/booking/submit?activity="+ encodeURIComponent(json_data['activity']) + '&booking_date=' + encodeURIComponent(json_data['booking_date']);
             });
          },


        DataSave: async function() {
            var self = this;
            var form = $('#court_form');
            var values = {};
            var serialize_form = form.serializeArray();

            let activity_id = $(form).find('input[name="activity_id"]').val();
            let date = $(form).find('input[name="date"]').val();

            if (!date) {
                alert("Please select a date.");
                return;
            }

            let today = new Date();
            today.setHours(0,0,0,0);
            let selected_date = new Date(date);
            selected_date.setHours(0,0,0,0);
            let fifteenDaysLater = new Date(today); // Create a new Date object with today's date

            // Add 15 days
            fifteenDaysLater.setDate(today.getDate() + 15);

            console.log("fifteenDaysLater", fifteenDaysLater);

            if (!activity_id) {
                alert("Please select an activity.");
                return;
            } else if (selected_date < today) {
                alert("Please select a date must be today or future Date.");
                return;
            }
             else if (selected_date > fifteenDaysLater) {
                alert("Advance Booking is only possible up to 15 days");
                return;
            }

            values['activity_id'] = activity_id;
            values['date'] = date;
            return new Promise(function(resolve, reject) {
                resolve(values);
            });
        },

    });



    publicWidget.registry.courtBookingFormCourtChoosing = publicWidget.Widget.extend({
        selector: '#court_booking_availability_form',
        events: {
               'click .update_time_slot_availability': '_updateTimeslotAvailability',
        },
        _updateTimeslotAvailability: async function (ev) {
            console.log("_showTimeslotAvailability")
            ev.preventDefault();
            var self = this;
            var values = await self.DataSave();
            ajax.jsonRpc(
                '/court/show/availability', 'call', values
            ).then(function (json_data) {
                window.location.href = "/court/booking/submit?activity="+ encodeURIComponent(json_data['activity']) + '&booking_date=' + encodeURIComponent(json_data['booking_date']);
             });
          },


        DataSave: async function() {
            var self = this;
            var form = $('#check_availability');
            var values = {};
            var serialize_form = form.serializeArray();

            let activity_id = $(form).find('input[name="activity"]').val();
            let date = $(form).find('input[name="date"]').val();

            if (!date) {
                alert("Please select a date.");
                return;
            }

            let today = new Date();
            today.setHours(0,0,0,0);
            let selected_date = new Date(date);
            selected_date.setHours(0,0,0,0);
            let fifteenDaysLater = new Date(today); // Create a new Date object with today's date

            // Add 15 days
            fifteenDaysLater.setDate(today.getDate() + 15);

            if (!activity_id) {
                alert("Please select an activity.");
                return;
            } else if (selected_date < today) {
                alert("Please select a date must be today or future Date");
                return;
            } else if (selected_date > fifteenDaysLater) {
                alert("Advance Booking is only possible up to 15 days");
                return;
            }

            values['activity_id'] = activity_id;
            values['date'] = date;
            return new Promise(function(resolve, reject) {
                resolve(values);
            });
        },
    });

    publicWidget.registry.FinalConfirmation = publicWidget.Widget.extend({
        selector: '#confirm_court_booking',
        events: {
               'click .submit_booking': '_submitCourtBooking',
        },

        _submitCourtBooking: async function (ev) {
            console.log("_submitCourtBooking");
            ev.preventDefault();

            var self = this;
            var $button = $(ev.currentTarget);

            // Disable the button to prevent multiple clicks
            if ($button.prop('disabled')) {
                return; // Already clicked once
            }
            $button.prop('disabled', true);
            $button.text('Processing...'); // Optional: change button text

            try {
                var values = await self.DataSave();
                console.log(values, "VALUESSSS");

                ajax.jsonRpc('create', 'call', values).then(function (json_data) {
                    window.location.href = "/court/booking/final_submit?access_token=" + encodeURIComponent(json_data['access_token']);
                }).catch(function () {
                    // If there's an error, re-enable the button so the user can retry
                    $button.prop('disabled', false).text('Book Now');
                });
            } catch (err) {
                console.error("Error during booking:", err);
                $button.prop('disabled', false).text('Book Now');
            }
        },





          DataSave: async function() {
            var self = this;
            var form = $('#court_final_submit');
            var values = {};
            var serialize_form = form.serializeArray();

            let activity_id = $(form).find('input[name="activity_id"]').val();
            let court_id = $(form).find('input[name="court_id"]').val();
            let slot_id = $(form).find('input[name="slot_id"]').val();
            let date_from = $(form).find('input[name="date_from"]').val();
            let date_to = $(form).find('input[name="date_from"]').val();

            values['activity_id'] = activity_id;
            values['court_id'] = court_id;
            values['slot_id'] = slot_id;
            values['date_from'] = date_from;
            values['date_to'] = date_to;
            return new Promise(function(resolve, reject) {
                resolve(values);
            });
        },
    });



});