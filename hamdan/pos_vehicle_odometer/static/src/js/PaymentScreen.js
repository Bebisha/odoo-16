odoo.define('pos_receipt_a4.PaymentScreen', function(require) {
    'use strict';

    const PaymentScreen = require("point_of_sale.PaymentScreen");
    const Registries = require('point_of_sale.Registries');
    var core = require('web.core');
    var _t = core._t;

    const CustomPaymentScreen = (PaymentScreen) =>
        class extends PaymentScreen {
            constructor() {
                super(...arguments);
                this.currentOrder.set_to_invoice(true);
            }

        };

    Registries.Component.extend(PaymentScreen, CustomPaymentScreen);

    return PaymentScreen;
});
