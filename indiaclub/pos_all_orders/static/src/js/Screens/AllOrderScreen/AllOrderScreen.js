odoo.define('pos_all_orders.AllOrderScreen', function(require) {
    'use strict';

    const PosComponent = require('point_of_sale.PosComponent');
    const { useListener } =require("@web/core/utils/hooks");
    const Registries = require('point_of_sale.Registries');
    var rpc = require('web.rpc');
    var core = require('web.core');
    var Qweb = core.qweb;
    const { onMounted, onWillUnmount, useState } = owl;

    class AllOrderScreen extends PosComponent {
        setup(){
            super.setup();

            this.state = {
                order: this.props.orders
            };
        }

        pay_pos_order() {
            const tr = event.target.closest('tr');
            const orderId = tr ? tr.getAttribute('data-id') : null;
            const selectedOrder = this.state.order.find(o => o.id == orderId);
            rpc.query({
                model: 'pos.order',
                method: 'search_read',
                domain: [['id', '=', parseInt(orderId)]],
            }).then(order => {
                this.showScreen('PaymentAllOrders', { order: order[0] });
            })


        }


        print_pos_order() {
            var self = this;
            const tr = event.target.closest('tr');
            const orderId = tr ? tr.getAttribute('data-id') : null;

            if (!orderId) {
                console.error('Order ID not found');
                return;
            }

            this.rpc({
                model: 'pos.order',
                method: 'data_for_print',
                args: [parseInt(orderId)],
            }).then(data => {
                if (!data || !data.order) {
                    console.warn('Invalid data from backend');
                    return;
                }
                this.showScreen('CustomReceiptScreen', {order: data.order});
            }).catch(err => {
                console.error('Failed to fetch order data:', err);
            });
        }

        back() {
            this.showScreen('ProductScreen');
        }
    };

    AllOrderScreen.template = 'AllOrderScreen';
    Registries.Component.add(AllOrderScreen);
    return AllOrderScreen;

});