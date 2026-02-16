odoo.define('pos_all_orders.PaymentLinesCustom', function(require) {
    'use strict';

    const PosComponent = require('point_of_sale.PosComponent');
    const Registries = require('point_of_sale.Registries');

    class PaymentLinesCustom extends PosComponent {
        formatLineAmount(paymentline) {
            return paymentline;
        }
        selectedLineClass(line) {
            return { 'payment-terminal': line.get_payment_status() };
        }
        unselectedLineClass(line) {
            return {};
        }
    }
    PaymentLinesCustom.template = 'PaymentLinesCustom';

    Registries.Component.add(PaymentLinesCustom);

    return PaymentLinesCustom;
});
