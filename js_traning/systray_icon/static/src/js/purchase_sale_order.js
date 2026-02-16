/** @odoo-module **/
import core from 'web.core';
import SystrayMenu from 'web.SystrayMenu';
import Widget from 'web.Widget';
import rpc from 'web.rpc';


var qweb = core.qweb;

// Define your SystrayWidget
const SystrayWidget = Widget.extend({
    template: 'IconSystrayDropdown',
    events: {
        'click .o-dropdown': '_onClick',
//        'click .create_purchase_order': '_createPurchaseOrder'
        'click .button1': '_handleButton1Click',
        'click .button2': '_handleButton2Click',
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
        ev.stopPropagation();
//        this._createPurchaseOrder()
    },
    _onClickOutside: function(ev) {
        var dropBox = this.$('#systray_notif');
        if (!dropBox.is(ev.target) && dropBox.has(ev.target).length === 0) {
            dropBox.hide();
        }
    },
//    _createPurchaseOrder: function() {
//
//    },
    _handleButton1Click: function() {
         rpc.query({
        model: 'purchase.order',
        method: 'create_purchase_orders',
        }).then(function(purchase_order) {
        console.log(purchase_order, 'ooooooo');
        let tableHTML = '<table><tr><th>Name</th><th>Vendor</th><th>Buyer</th><th>Total</th><th>Status</th></tr>';
        for (let i = 0; i < purchase_order.length; i++) {
            let purchase = purchase_order[i];
            tableHTML += '<tr><td>' + purchase.name + '</td><td>' + purchase.partner_id + '</td><td>' + purchase.user_id + '</td><td>' + purchase.amount_total + '</td><td>' + purchase.state + '</td></tr>';
        }
        tableHTML += '</table>';

        $('.systray_notification').html(tableHTML);
        }).catch(function(error) {
        console.error("Error:", error);
        // Handle error if necessary

    });
    },
    _handleButton2Click: function() {
       rpc.query({
        model: 'sale.order',
        method: 'search_read',
        domain: [['state', '=', 'draft']],
     }).then(function(sale_order) {
        console.log(sale_order, 'ooooooo');
        let tableHTML = '<table><tr><th>Name</th><th>Customer</th><th>Sales Person</th><th>Total</th><th>Status</th></tr>';
        for (let i = 0; i < sale_order.length; i++) {
            let sale = sale_order[i];
            tableHTML += '<tr><td>' + sale.name + '</td><td>' + sale.partner_id + '</td><td>' + sale.user_id + '</td><td>' + sale.amount_total + '</td><td>' + sale.state + '</td></tr>';
        }
        tableHTML += '</table>';

        $('.systray_notification').html(tableHTML);
    });
    },
});

SystrayMenu.Items.push(SystrayWidget);
export default SystrayWidget;
