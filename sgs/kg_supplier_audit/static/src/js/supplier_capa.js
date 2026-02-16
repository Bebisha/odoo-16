odoo.define('kg_supplier_audit.audi_calendar_form', function(require){
    "use strict";
    var publicWidget = require('web.public.widget');
    var core = require('web.core');
    var ajax = require('web.ajax');
    var rpc = require('web.rpc');
    const Dialog = require('web.Dialog');
    var _t = core._t;

    publicWidget.registry.AuditSchedule = publicWidget.Widget.extend({
        selector: '#audi_calendar_form',
        events: {
               'click .o_js_calendar_navigate': '_onCalendarNavigate',
               'click .open_column': '_openWindow',
               'click .close_view': '_closeWindow',
        },


        _onCalendarNavigate: function (ev) {
            const parent = this.$('.o_audit_month:not(.d-none)');
            let monthID = parseInt(parent.attr('id').split('-')[1]);
            monthID += ((this.$(ev.currentTarget).attr('id') === 'nextCal') ? 1 : -1);
            parent.find('table').removeClass('d-none');
            parent.find('.o_audit_no_slot_month_helper').remove();
            parent.addClass('d-none');
            const $month = $(`div#month-${monthID}`).removeClass('d-none');
            this.$('.o_slot_selected').removeClass('o_slot_selected');

        },

        _openWindow: function (ev) {
            var self = this;
            $('.open_column').attr('style', 'border: none;');
            var element = $(ev.currentTarget).closest('.open_column')
            $(element).attr('style', 'border: 2px solid rgb(136, 153, 141);');
            ev.preventDefault();
            var $current = $(ev.currentTarget);
            var day = $current.closest('.open_column').attr('day');
            var month = $current.closest('.open_column').attr('month');
            var title = $current.closest('.open_column').attr('title');
            var day_class = '#hidden_box'+month+day
            console.log("day_class", day_class)
            if (title == null) {
                $(day_class).modal('show');
            }

        },

        _closeWindow: function (ev) {
            ev.preventDefault();
            var self = this;
            var $current = $(ev.currentTarget);
            var day = $current.closest('.close_view').attr('day');
            var month = $current.closest('.close_view').attr('month');
            var day_class = '#hidden_box'+month+day
            $(day_class).modal('hide');

        },



    });


});