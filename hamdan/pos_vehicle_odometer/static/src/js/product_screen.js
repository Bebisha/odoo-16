/** @odoo-module **/
import { ProductScreen } from "@stock/stock_forecasted/forecasted_buttons";
import { patch } from '@web/core/utils/patch';

//const { onWillStart } = owl;

patch(ProductScreen.prototype, 'pos_vehicle_odometer.ProductScreen',{
    setup() {
        this._super.apply();
//        onWillStart(async () =>{
//            const res = await this.orm.call(this.resModel, 'read', [this.productId], {fields: ['bom_ids']});
//            this.bomId = res[0].bom_ids && res[0].bom_ids[0];
//        });
    },

    async _onClickPay() {
            adfadfad
            if (this.env.pos.get_order().orderlines.some(line => line.get_product().tracking !== 'none' && !line.has_valid_product_lot()) && (this.env.pos.picking_type.use_create_lots || this.env.pos.picking_type.use_existing_lots)) {
                const { confirmed } = await this.showPopup('ConfirmPopup', {
                    title: this.env._t('Some Serial/Lot Numbers are missing'),
                    body: this.env._t('You are trying to sell products with serial/lot numbers, but some of them are not set.\nWould you like to proceed anyway?'),
                    confirmText: this.env._t('Yes'),
                    cancelText: this.env._t('No')
                });
                if (confirmed) {
                    this.showScreen('PaymentScreen');
                }
            } else {
                this.showScreen('PaymentScreen');
            }
        }
});




odoo.define('pos_vehicle_odometer.PosVehicleOrderScreen', function (require) {
    'use strict';
    console.log("566666666666666")
    const { sprintf } = require('web.utils');
    const { parse } = require('web.field_utils');
    const { useListener } = require("@web/core/utils/hooks");
    const ControlButtonsMixin = require('point_of_sale.ControlButtonsMixin');
    const NumberBuffer = require('point_of_sale.NumberBuffer');
    const Registries = require('point_of_sale.Registries');
    const SaleOrderFetcher = require('pos_sale.SaleOrderFetcher');
    const PosComponent = require('point_of_sale.PosComponent');
    const contexts = require('point_of_sale.PosContext');
    const { Orderline } = require('point_of_sale.models');

    const { onMounted, onWillUnmount, useState } = owl;

    class PosVehicleOrderScreen extends ControlButtonsMixin(PosComponent) {
        setup() {
            super.setup();
            useListener('close-screen', this.close);
            useListener('click-sale-order', this._onClickSaleOrder);
            useListener('next-page', this._onNextPage);
            useListener('prev-page', this._onPrevPage);
            useListener('search', this._onSearch);

            SaleOrderFetcher.setComponent(this);
            this.orderManagementContext = useState(contexts.orderManagement);

            onMounted(this.onMounted);
            onWillUnmount(this.onWillUnmount);
        }
        async _onClickPay() {
            if (this.env.pos.get_order().orderlines.some(line => line.get_product().tracking !== 'none' && !line.has_valid_product_lot()) && (this.env.pos.picking_type.use_create_lots || this.env.pos.picking_type.use_existing_lots)) {
                const { confirmed } = await this.showPopup('ConfirmPopup', {
                    title: this.env._t('Some Serial/Lot Numbers are missing'),
                    body: this.env._t('You are trying to sell products with serial/lot numbers, but some of them are not set.\nWould you like to proceed anyway?'),
                    confirmText: this.env._t('Yes'),
                    cancelText: this.env._t('No')
                });
                if (confirmed) {
                    this.showScreen('PaymentScreen');
                }
            } else {
                this.showScreen('PaymentScreen');
            }
        }

    }
//    SaleOrderManagementScreen.template = 'SaleOrderManagementScreen';
//    SaleOrderManagementScreen.hideOrderSelector = true;

    Registries.Component.add(PosVehicleOrderScreen);

    return PosVehicleOrderScreen;
});
