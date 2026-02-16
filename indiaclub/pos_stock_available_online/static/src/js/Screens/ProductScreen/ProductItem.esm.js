/** @odoo-module **/

import ProductItem from "point_of_sale.ProductItem";
import Registries from "point_of_sale.Registries";
import {format} from "web.field_utils";
import utils from "web.utils";
import { useService } from "@web/core/utils/hooks";
import { useState } from "@odoo/owl";
var rpc = require('web.rpc');

const StockProductItem = (ProductItem) =>
    class StockProductItem extends ProductItem {
        setup() {
            this.rpc = useService("rpc");
            this.state = useState({
                available_qty: null,
            });
        }

        format_quantity(quantity,product_id) {
            const unit = this.env.pos.units_by_id[this.props.product.uom_id[0]];
            rpc.query({
                model: 'product.product',
                method: 'search_read',
                domain: [['id', '=', parseInt(product_id)]],
                fields: ['name', 'id', 'available_qty']
            }).then((result) => {
                if (result.length > 0) {
                    const available_qty = result[0].available_qty;

                    this.state.available_qty = available_qty;
                }
            });
            var formattedQuantity = `${this.state.available_qty}`;
            if (unit) {
                if (unit.rounding) {
                    var decimals = this.env.pos.dp["Product Unit of Measure"];
                    formattedQuantity = format.float(this.state.available_qty, {
                        digits: [69, decimals],
                    });
                } else {
                    formattedQuantity = utils.round_precision(this.state.available_qty, 1).toFixed(0);
                }
            }
            return `${formattedQuantity}`;
        }
        get display_total_quantity() {
            return this.format_quantity(this.total_quantity);
        }
        get total_quantity() {
            return this.warehouses.reduce(
                (partialSum, warehouse) => partialSum + warehouse.quantity,
                0
            );
        }
        get warehouses() {
            return this.props.product.warehouse_info;
        }
    };

Registries.Component.extend(ProductItem, StockProductItem);
