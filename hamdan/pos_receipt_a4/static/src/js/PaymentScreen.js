odoo.define('pos_receipt_a4.PaymentScreen', function(require) {
    'use strict';

    const screens = require("point_of_sale.PaymentScreen");
    const Registries = require('point_of_sale.Registries');
    var core = require('web.core');
    var _t = core._t;
    screens.prototype._isOrderValid = async function(isForceValidate){
        if (!this.currentOrder.partner) {
            const { confirmed } = await this.showPopup('ConfirmPopup', {
                title: this.env._t('Please select the Customer'),
                body: this.env._t(
                    'You need to select the customer before you Validate an Order an order.'
                ),
            });
            return false;
        }

    return screens;
    }
});