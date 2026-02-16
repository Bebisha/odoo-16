odoo.define('bi_multi_uom_pricelist.models', function (require) {
"use strict";

    const { patch } = require("@web/core/utils/patch");
    const PosComponent = require('point_of_sale.PosComponent');
    const ProductScreen = require('point_of_sale.ProductScreen');
    const { useListener } = require("@web/core/utils/hooks");
    const Registries = require('point_of_sale.Registries');
    const AbstractAwaitablePopup = require('point_of_sale.AbstractAwaitablePopup');
    const PosDB = require('point_of_sale.DB');
    const { Product } = require('point_of_sale.models');

    patch(Product.prototype, "ProductInherit", {
        get_unit() {
            var unit_id = this.uom_id;
            if (!unit_id) {
                return undefined;
            }

            unit_id = unit_id[0];
            if (!this.pos) {
                return undefined;
            }

            if(this.applicablePricelistItems){
            for (const key in this.applicablePricelistItems) {
                const items = this.applicablePricelistItems[key];
                for (const item of items) {
                    console.log(this.product_tmpl_id)
                    if (item.product_tmpl_id && item.product_tmpl_id[0] === this.product_tmpl_id) {
                        unit_id = item.uom_id[0];
                        return this.pos.units_by_id[unit_id];
                    }
                }
            }}

            return this.pos.units_by_id[unit_id];
        }

})
});

