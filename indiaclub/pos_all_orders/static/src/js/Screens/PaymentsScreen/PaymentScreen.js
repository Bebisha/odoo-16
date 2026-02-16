odoo.define('pos_all_orders.PaymentScreen', function(require) {
    "use strict";

    const PaymentScreen = require('point_of_sale.PaymentScreen');
    const Registries = require('point_of_sale.Registries');
    const { onMounted } = owl;

    const POSPaymentScreen = PaymentScreen => class extends PaymentScreen {
        setup() {
            super.setup();
            const order = this.currentOrder;
            const lines = order.get_paymentlines(); // proper array
            lines.forEach(line => order.remove_paymentline(line));
        }
    };

    Registries.Component.extend(PaymentScreen, POSPaymentScreen);

    return PaymentScreen;
});
