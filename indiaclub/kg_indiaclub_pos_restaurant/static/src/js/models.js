odoo.define('kg_indiaclub_pos_restaurant.models', function (require) {
"use strict";

const { PosGlobalState, Order, Orderline, Payment } = require('point_of_sale.models');
const Registries = require('point_of_sale.Registries');
const Printer = require('point_of_sale.Printer').Printer;
const core = require('web.core');
const QWeb = core.qweb;

const KGPosRestaurantOrder = (Order) => class PosRestaurantOrder extends Order {

    async printChanges(){
        let isPrintSuccessful = true;
        const d = new Date();
        let date = d.getDate();
        let month = d.getMonth();
        let hours = '' + d.getHours();
        hours = hours.length < 2 ? ('0' + hours) : hours;
        let minutes = '' + d.getMinutes();
        minutes = minutes.length < 2 ? ('0' + minutes) : minutes;

        for (const printer of this.pos.unwatched.printers) {
            const changes = this._getPrintingCategoriesChanges(printer.config.product_categories_ids);
            if (changes['new'].length > 0 || changes['cancelled'].length > 0) {
                const printingChanges = {
                    new: changes['new'],
                    cancelled: changes['cancelled'],
                    table_name: this.pos.config.iface_floorplan ? this.getTable().name : false,
                    floor_name: this.pos.config.iface_floorplan ? this.getTable().floor.name : false,
                    name: this.name || 'unknown order',
                    cashier: this.pos.config.user_id,
                    outlet: this.pos.config.session_id,
                    time: {
                        hours,
                        minutes,
                    },
                    dates: {
                        date,
                        month,
                    },
                };
                const receipt = QWeb.render('OrderChangeReceipt', { changes: printingChanges,widget:this, pos: this.pos, receipt: this.export_for_printing() });
                const result = await printer.print_receipt(receipt);
                if (!result.successful) {
                    isPrintSuccessful = false;
                }
            }
        }
       return isPrintSuccessful;
    }
}
Registries.Model.extend(Order, KGPosRestaurantOrder);
});