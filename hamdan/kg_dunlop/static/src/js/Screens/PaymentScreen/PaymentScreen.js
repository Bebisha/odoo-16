odoo.define('kg_dunlop.PaymentScreen', function (require) {
    'use strict';

    const PaymentScreen = require('point_of_sale.PaymentScreen');
    const Registries = require('point_of_sale.Registries');
    const PosProductStock = (PaymentScreen) =>
        class extends PaymentScreen {
            async _finalizeValidation() {
                await super._finalizeValidation();
                const order = this.env.pos.get_order();
                const order_lines = order.get_orderlines();
                for (const line of order_lines) {
                    var quantity = line.get_quantity();
                    var product = line.get_product();
                    product.qty_available -= quantity
                }
            }
        };

    Registries.Component.extend(PaymentScreen, PosProductStock);
    return PaymentScreen;
});
