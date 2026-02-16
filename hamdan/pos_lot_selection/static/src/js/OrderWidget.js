/*
    Copyright 2022 Camptocamp SA
    License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl)
*/

odoo.define("pos_lot_selection.CustomOrderWidget", function (require) {
    "use strict";

    const Registries = require("point_of_sale.Registries");
    const OrderWidget = require("point_of_sale.OrderWidget");
    var { Orderline } = require('point_of_sale.models');
    var core = require('web.core');
    var rpc = require('web.rpc');


    const CustomOrderWidget = (OrderWidget) =>
        class extends OrderWidget {
            /**
             * @override
             */
           GetProductLot(product_id,lot){
//            """This function is for check whether lot number exit or not"""
	        var self = this;
            return rpc.query({
            model: 'stock.lot',
            method: 'lot_qty_check',
            args: [product_id,lot],
            }).then(function (data) {
                self.data = data;
                if (data ==0){
                Gui.showPopup("WarningPopup", {
                title : _t("Unavailable QTY"),
                body : _t("The Lot/Serial number have not available qty,Try another one"),
                confirmText: _t("OK")
                 });
                                }
               });
	     }
	     async _editPackLotLines(event) {
//	        """This function check the lot when the product is added from orderline"""
            const orderline = event.detail.orderline;
            const isAllowOnlyOneLot = orderline.product.isAllowOnlyOneLot();
            const packLotLinesToEdit = orderline.getPackLotLinesToEdit(isAllowOnlyOneLot);
            const { confirmed, payload } = await this.showPopup('EditListPopup', {
                title: this.env._t('Lot/Serial Number(s) Required'),
                isSingleItem: isAllowOnlyOneLot,
                array: packLotLinesToEdit,
            });
            if (confirmed) {
                // Segregate the old and new packlot lines
                const modifiedPackLotLines = Object.fromEntries(
                    payload.newArray.filter(item => item.id).map(item => [item.id, item.text])
                );
                const newPackLotLines = payload.newArray
                    .filter(item => !item.id)
                    .map(item => ({ lot_name: item.text }));

                orderline.setPackLotLines({ modifiedPackLotLines, newPackLotLines });
                var product_id = orderline.product.id;
                var qty = orderline.quantity;
                if (payload.newArray.length){
                    var lot = payload.newArray[0]['text'];
                    var result = this.GetProductLot (product_id,[lot]);
                }
            }
            this.order.select_orderline(event.detail.orderline);
        }
        };

    Registries.Component.extend(OrderWidget, CustomOrderWidget);
    return OrderWidget;
});
