odoo.define('kg_pos_kot_restriction.models', function (require) {
    "use strict";

var { Order } = require('point_of_sale.models');
const Registries = require('point_of_sale.Registries');
const Printer = require('point_of_sale.Printer').Printer;
const core = require('web.core');
const QWeb = core.qweb;
var utils = require('web.utils');
var round_pr = utils.round_precision;

const KGOrder = (Order) => class KGOrder extends Order {
    _loadRestaurantPrinter(printers) {
        this.unwatched.printers = [];
        // list of product categories that belong to one or more order printer
        this.printers_category_ids_set = new Set();
        for (let printerConfig of printers) {
            let printer = this.create_printer(printerConfig);
            printer.config = printerConfig;
            this.unwatched.printers.push(printer);
            for (let id of printer.config.product_categories_ids) {
                this.printers_category_ids_set.add(id);
            }
        }
        this.config.iface_printers = !!this.unwatched.printers.length;
    }

    printable() {
        return true; // All products are printable now
    }

    _getPrintingCategoriesChanges(categories) {
        return {
            new: this.printingChanges['new'],
            cancelled: this.printingChanges['cancelled'],
        }
    }

 }

Registries.Model.extend(Order, KGOrder);
});