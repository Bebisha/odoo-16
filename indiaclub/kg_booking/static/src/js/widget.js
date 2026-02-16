//odoo.define('kg_booking.am_pm_float', function (require) {
//    'use strict';
//
//    var FieldFloat = require('web.basic_fields').FieldFloat;
//
//    var AmPmFloat = FieldFloat.extend({
//
//        // Override the format_value method to format the value as a time string in AM/PM format
//        format_value: function (value, options) {
//            var hours = Math.floor(value);
//            console.log("hrssssssssssssss",hours)
//            var minutes = Math.round((value - hours) * 60);
//            var ampm = hours >= 12 ? 'PM' : 'AM';
//            hours = hours % 12;
//            hours = hours ? hours : 12; // the hour '0' should be '12'
//            minutes = minutes < 10 ? '0' + minutes : minutes;
//            var timeString = hours + ':' + minutes + ' ' + ampm;
//            return timeString;
//        },
//    });
//
//    // Register the custom widget
//    fieldRegistry.add('am_pm_float', AmPmFloat);
//
//    return {
//        AmPmFloat: AmPmFloat,
//    };
//});