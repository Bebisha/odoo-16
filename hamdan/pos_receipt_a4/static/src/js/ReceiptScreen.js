odoo.define('pos_receipt_a4.ReceiptScreen', function (require) {
    "use strict";
    const { useRef } = owl;
    const { onMounted } = owl;

    const ReceiptScreen = require('point_of_sale.ReceiptScreen');
    const Registries = require('point_of_sale.Registries');
    const PosComponent = require('point_of_sale.PosComponent');
    const { useListener } = require("@web/core/utils/hooks");
    var rpc = require('web.rpc');

    console.log("@@@@@@@@@@@@")
    const PosReceiptScreenExt = ReceiptScreen =>
        class extends ReceiptScreen {
            setup() {
            super.setup();
            useListener('validate-order', () => this.validateOrder(false));
            useListener('print-A4Receipt', this.printA4Receipt);
            }

            async printA4Receipt(ev) {
                var self = this;
                var model = 'pos.order';
                var domain = [];
                var partner_id = this.env.pos.selectedOrder.partner;
                var order_ref = this.env.pos.selectedOrder.name;
                console.log("order_ref", order_ref)
                if (partner_id != null) {
                    rpc.query({
                        model: model,
                        method: 'create_invoice_order',
                        args: [order_ref]
                    }).then(function (data) {
                        self.env.legacyActionManager.do_action('account.account_invoices', {
                                additional_context: {
                                    active_ids: [data],
                                },
                            });
                    });
                }
                else {
                    await self.showPopup('ErrorPopup', {
                        title: self.env._t('Error'),
                        body: self.env._t(
                            'There is no customer to print invoice.'
                        ),
                });
                }
            }
        };

    Registries.Component.extend(ReceiptScreen, PosReceiptScreenExt);

    return ReceiptScreen;

});
