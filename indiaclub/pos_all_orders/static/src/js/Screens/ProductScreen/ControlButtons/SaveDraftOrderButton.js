odoo.define('pos_all_orders.SaveDraftOrderButton', function (require) {
    'use strict';

    const PosComponent = require('point_of_sale.PosComponent');
    const ProductScreen = require('point_of_sale.ProductScreen');
    const Order = require('point_of_sale.models');
    const { useListener } = require("@web/core/utils/hooks");
    const { Gui } = require('point_of_sale.Gui');
    const rpc = require('web.rpc');
    const Registries = require('point_of_sale.Registries');

    class SaveDraftOrderButton extends PosComponent {
        setup() {
            super.setup();
            useListener('click', this.onClick);
        }


        async onClick() {
            const order = this.env.pos.get_order();
            if (!order) {
                Gui.showNotification({ title: 'Error', body: 'No order to save!' });
                return;
            }
            const orderData = {
                ...order.export_as_JSON(),
                session_id: this.env.pos.pos_session.id,
            };
             const ordersToSync = [orderData];

            try {
                var args = [_.map(ordersToSync, function (order) {
                return {
                    id: order.uid || order.id, // use uid if available, fallback to id
                    data: order
                    };
                })];
                const result = await rpc.query({
                    model: 'pos.order',
                    method: 'create_from_ui',
                    args: args,
                });
                const orderIds = result.map(r => r.id);

                if (orderIds.length > 0) {
                    await rpc.query({
                        model: 'pos.order',
                        method: 'write',
                        args: [orderIds, { is_transferred: true }],
                    });
                }

                Gui.showNotification('Draft order saved successfully!');

            } catch (error) {
                console.error(error);
                Gui.showNotification('Failed to save draft order.');
            }
        }
    }

    SaveDraftOrderButton.template = 'SaveDraftOrderButton';

    ProductScreen.addControlButton({
        component: SaveDraftOrderButton,
        condition: function () {
            return true;
        },
    });

    Registries.Component.add(SaveDraftOrderButton);

    return SaveDraftOrderButton;
});
