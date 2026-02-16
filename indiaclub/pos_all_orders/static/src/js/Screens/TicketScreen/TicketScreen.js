odoo.define('pos_all_orders.TicketScreen', function (require) {
    'use strict';

    const PosComponent = require('point_of_sale.PosComponent');
    const TicketScreen = require('point_of_sale.TicketScreen');
    const Registries = require('point_of_sale.Registries');
    const { useAutofocus } = require("@web/core/utils/hooks");
    const { parse } = require('web.field_utils');
    const { useState } = owl;
    var rpc = require('web.rpc');

    const PosResTicketScreen = (TicketScreen) =>
        class extends TicketScreen {

            getFilteredOrderList() {
                if (this._state.ui.filter == 'SYNCED') return this._state.syncedOrders.toShow;

                const filterCheck = (order) => {
                    if (this._state.ui.filter && this._state.ui.filter !== 'ACTIVE_ORDERS') {
                        const screen = order.get_screen_data();
                        return this._state.ui.filter === this._getScreenToStatusMap()[screen.name];
                    }
                    return true;
                };

                const { fieldName, searchTerm } = this._state.ui.searchDetails;
                const searchField = this._getSearchFields()[fieldName];
                const searchCheck = (order) => {
                    if (!searchField) return true;
                    const repr = searchField.repr(order);
                    if (repr === null) return true;
                    if (!searchTerm) return true;
                    return repr && repr.toString().toLowerCase().includes(searchTerm.toLowerCase());
                };

                const notInBackendCheck = (order) => {
                    rpc.query({
                        model: 'pos.order',
                        method: 'search_read',
                        domain: [['order_name', '=', order['name']]],
                    }).then(pos_order => {
                    if (pos_order.length >= 1 && pos_order[0].state != 'draft'){
                        this.env.pos.removeOrder(order);
                    }
                    })
                    return true;
                };

                const predicate = (order) => {
                    return filterCheck(order) && searchCheck(order) && notInBackendCheck(order);
                };

                return this._getOrderList().filter(predicate);
            }
        };

    Registries.Component.extend(TicketScreen, PosResTicketScreen);

});
