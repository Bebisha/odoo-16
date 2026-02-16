odoo.define('pos_all_orders.CustomReceiptScreen', function (require) {
    'use strict';

    const PosComponent = require('point_of_sale.PosComponent');
    const Registries = require('point_of_sale.Registries');
    const { onMounted } = owl;

    class CustomReceiptScreen extends PosComponent {
        setup() {
            super.setup();
            this.order = this.props.order || null;
        }

        printReceipt() {
            if (this.order) {
                window.print();
            }
        }

        _addNewOrder() {
                this.env.pos.add_new_order();
        }

        get nextScreen() {
                return { name: 'ProductScreen' };
        }

        orderDone() {
                this._addNewOrder();
                const { name, props } = this.nextScreen;
                this.showScreen(name, props);
                if (this.env.pos.config.iface_customer_facing_display) {
                    this.env.pos.send_current_order_to_customer_facing_display();
                }
            }

        back() {
            var session = this.env.pos.config.current_session_id[0]
            var self = this;
            this.rpc({
                model: 'pos.session',
                method: 'get_all_order_config',
                args: [[]],
            }).then(function(result){
                if ( result.config == 'current_session'){
                    self.rpc({
                        model: 'pos.session',
                        method: 'get_all_order',
                        args: [[], {session: session}],
                    }).then(function(order){
                        self.showScreen('AllOrderScreen', {
                            orders: order,
                            pos: self.env.pos
                        });
                    });
                }
                else if ( result.config == 'past_order'){
                    self.showScreen('AllOrderScreen', {
                        orders: self.env.pos.pos_orders,
                        pos: self.env.pos
                    });
                }
                else if (result.config == 'last_n'){
                    self.rpc({
                        model: 'pos.session',
                        method: 'get_all_order',
                        args: [[], {session: session, n_days: result.n_days}],
                    }).then(function(order){
                        self.showScreen('AllOrderScreen', {
                            orders: order,
                            pos: self.env.pos
                        });
                    });
                }
                else{
                    self.showScreen('AllOrderScreen', {
                        orders: self.env.pos.pos_orders,
                        pos: self.env.pos
                    });
                }
            });
        }
    }

    CustomReceiptScreen.template = 'CustomReceiptScreen';

    Registries.Component.add(CustomReceiptScreen);


    return CustomReceiptScreen;
});
