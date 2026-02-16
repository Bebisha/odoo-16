/** @odoo-module **/
import core from 'web.core';
import SystrayMenu from 'web.SystrayMenu';
import Widget from 'web.Widget';
import rpc from 'web.rpc';


var qweb = core.qweb;

const SystrayWidget = Widget.extend({
    template: 'IconSystrayDropdown',
    events: {
        'click .o-dropdown': '_onClick',
        'click .create_purchase_order': '_createPurchaseOrder', // Add event handler for the purchase order option
    },
    init: function (parent, options) {
        this._super.apply(this, arguments);
        this._onClickOutsideBound = this._onClickOutside.bind(this);
    },
    start: function () {
        this._super.apply(this, arguments);
        $(document).on('click', this._onClickOutsideBound);
    },
    destroy: function () {
        this._super.apply(this, arguments);
        $(document).off('click', this._onClickOutsideBound);
    },
    _onClick: function(ev) {
        var self = this;
        let dropBox = $(ev.currentTarget.parentElement).find('#systray_notif');
        dropBox.toggle();
//        $('.systray_notification').html((qweb.render("SystrayDetails")));
        ev.stopPropagation();
        this._createPurchaseOrder()
//         $('.purchas').html((qweb.render("Purchase")));
    },
    _onClickOutside: function(ev) {
        var dropBox = this.$('#systray_notif');
        if (!dropBox.is(ev.target) && dropBox.has(ev.target).length === 0) {
            dropBox.hide();
        }
    },
    _createPurchaseOrder: function() {
        console.log( 'lllllllllllllllllllll');
        rpc.query({
            model: 'purchase.order',
            method: 'create_purchase_orders',
        }).then(function(purchase_order) {
         console.log( purchase_order,'ooooooo');
            let tableHTML = '<table><tr><th>Name</th><th>Customer</th><th>Sales Person</th><th>Total</th><th>Status</th></tr>';
            for (let i = 0; i < purchase_order.length; i++) {
                let purchase = purchase_order[i];
                tableHTML += '<tr><td>' + purchase.name + '</td><td>' + purchase.partner_id + '</td><td>' + purchase.user_id + '</td><td>' + purchase.amount_total + '</td><td>' + purchase.state + '</td></tr>';
            }
            tableHTML += '</table>';

            $('.systray_notification').html(tableHTML);
        });
    },
});

SystrayMenu.Items.push(SystrayWidget);
export default SystrayWidget;






//odoo.define('js_training.systray_icon', function (require) {
//    "use strict";
//
//    var SystrayMenu = require('web.SystrayMenu');
//    var Widget = require('web.Widget');
//
//    var SystrayIcon = Widget.extend({
//        template: 'SystrayIcon',
//
//        start: function () {
//            this.$('.toggle-icon').click(this._onClick.bind(this));
//            $(document).on('click', this._onOutsideClick.bind(this));
//            return this._super.apply(this, arguments);
//        },
//
//        _onClick: function (event) {
//
//            event.stopPropagation();
//            var $dropdown = this.$('.dropdown-content');
//            $dropdown.text('Icon clicked!').fadeIn('slow');
//        },
//
//        _onOutsideClick: function (event) {
//            var $dropdown = this.$('.dropdown-content');
//            if (!$dropdown.is(event.target) && $dropdown.has(event.target).length === 0) {
//                $dropdown.fadeOut('slow');
//            }
//        },
//    });
//
//    SystrayMenu.Items.push(SystrayIcon);
//
//    return SystrayIcon;
//});















///** @odoo-module **/
//import { registry } from "@web/core/registry";
//import { useService } from "@web/core/utils/hooks";
//import { Component } from "@odoo/owl";
//class SystrayIcon extends Component {
// setup() {
//   super.setup(...arguments);
//   this.action = useService("action");
//   this.textValue = "";
// }
// _onClick() {
//    // Set the text value to be displayed
//    this.textValue = "Clicked!"; // Update text value when clicked
//  }
//}
//
//}
//SystrayIcon.template = "systray_icon";
//export const systrayItem = {
// Component: SystrayIcon,
//};
//registry.category("systray").add("SystrayIcon", systrayItem,);