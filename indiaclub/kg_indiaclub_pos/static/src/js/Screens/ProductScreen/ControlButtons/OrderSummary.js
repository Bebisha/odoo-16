odoo.define('kg_indiaclub_pos.OrderSummary', function(require) {
    'use strict';

    const OrderSummary = require('point_of_sale.OrderSummary');
    const Registries = require('point_of_sale.Registries');
    const { float_is_zero } = require('web.utils');

    const KGOrderSummary = (OrderSummary) => class KGOrderSummary extends OrderSummary {
          getTax() {
            const total = this.props.order.get_total_with_tax();
            const totalWithoutTax = this.props.order.get_total_without_tax();
            const taxAmount = this.props.order.get_total_tax();

            return {
                hasTax: !float_is_zero(taxAmount, this.env.pos.currency.decimal_places),
                displayAmount: this.env.pos.format_currency(taxAmount),
            };
        }
    }
 Registries.Component.extend(OrderSummary, KGOrderSummary)

});
