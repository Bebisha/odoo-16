odoo.define('kg_indiaclub_pos.models', function (require) {
    "use strict";

var { PosGlobalState, Order , Orderline, Product } = require('point_of_sale.models');
const Registries = require('point_of_sale.Registries');
const Printer = require('point_of_sale.Printer').Printer;
const core = require('web.core');
const QWeb = core.qweb;
var utils = require('web.utils');
var round_pr = utils.round_precision;

const PosHrOrder = (Order) => class PosHrOrder extends Order {
//    constructor(obj, options) {
//        super(...arguments);
////        this.terminalServiceId = this.terminalServiceId || null;
//    }
//    init_from_JSON(json) {
////        super.init_from_JSON(...arguments);
//        var res = super.init_from_JSON(json);
//        this.name = _.str.sprintf(_t("KMM %s"), this.uid);
//    }
    export_as_JSON(){
        const json = super.export_as_JSON(...arguments);
        if (this.receipt_no){
            json.receipt_no = this.receipt_no
        }
        else{
            this.uid_kg = this.generate_unique_id_kg(),
            json.receipt_no = this.pos.config.conf_code + '/' + this.pos.pos_session.id + '/' + this.uid_kg;
        }
        return json;
    }
     export_for_printing() {
        const result = super.export_for_printing(...arguments);
        result.outlet = this.pos.config.name;
        if (this.receipt_no){
            result.receipt_no = this.receipt_no
        }
        else{
            this.uid_kg = this.generate_unique_id_kg(),
            result.receipt_no = this.pos.config.conf_code + '/' + this.pos.pos_session.id + '/' + this.uid_kg;
        }
        if (this.sh_order_date){
            result.sh_order_date = this.sh_order_date;
            result.reprint = this.is_reprint;
//            let date = new Date(this.sh_order_date);
//
//            result.formattedDate = {
//                year: date.getFullYear(),
//                month: date.getMonth(),
//                date: date.getDate(),
//                day: date.getDay(),
//                hour: date.getHours(),
//                minute: date.getMinutes(),
//                isostring: date.toISOString(),
//                localestring: date.toLocaleString(),
//                validation_date: this.sh_order_date,
//            };
        }

        result.street = this.pos.company.street;
        result.street2 = this.pos.company.street2;
        result.city = this.pos.company.city;
        result.state = this.pos.company.state_id[1];
        result.country = this.pos.company.country_id[1];
        return result;
    }
    generate_unique_id_kg() {
        function zero_pad(num,size){
            var s = ""+num;
            while (s.length < size) {
                s = "0" + s;
            }
            return s;
        }
        return zero_pad(this.pos.pos_session.login_number) +
        zero_pad(this.sequence_number,4);
    }
    get_total_with_tax() {
        console.log("tax qqqq",this.get_total_tax())

        return round_pr(this.get_total_without_tax() + this.get_total_tax());
    }
    get_unit_price(){
            return this.get_all_prices(1).priceWithoutTax;
    }
    async printChanges(){
        let isPrintSuccessful = true;
        let cashier = this.pos.get_cashier();
        const d = new Date();
//        let date = d.getDate();
//        let month = d.getMonth();
        let hours = '' + d.getHours();
        hours = hours.length < 2 ? ('0' + hours) : hours;
        let minutes = '' + d.getMinutes();
        minutes = minutes.length < 2 ? ('0' + minutes) : minutes;
        const monthName = d.toLocaleString('default', { month: 'long' });
        this.uid_kg = this.generate_unique_id_kg();

        for (const printer of this.pos.unwatched.printers) {
            const changes = this._getPrintingCategoriesChanges(printer.config.product_categories_ids);
            if (changes['new'].length > 0 || changes['cancelled'].length > 0) {
                const printingChanges = {
                    new: changes['new'],
                    cancelled: changes['cancelled'],
                    table_name: this.pos.config.iface_floorplan ? this.getTable().name : false,
                    floor_name: this.pos.config.iface_floorplan ? this.getTable().floor.name : false,
                    name: this.name || 'unknown order',
                    receipt_no: this.pos.config.conf_code + '/' + this.pos.pos_session.id + '/' + this.uid_kg,
                    kot_no: this.pos.config.conf_code + '/' + this.uid_kg,
                    cashier: cashier ? cashier.name : null,
                    outlet: this.pos.config.name,
                    month : monthName,
	                day : d.getDate(),
	                year: d.getFullYear(),
                    time: {
                        hours,
                        minutes,
                    },
//                    dates: {
//                        day,
//                        month,
//                    },
                };
//                console.log('ccccccccccc',this.pos.config.name,this.pos.order);
//                console.log('uuuuuuuu',printingChanges);
//                console.log('wwwwwwwwwwwwwwwwwww',this.pos.config.conf_code + '/' + this.pos.pos_session.id + '/' + this.uid_kg);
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
Registries.Model.extend(Order, PosHrOrder);

const KGOrderline = (Orderline) => class KGOrderline extends Orderline {
    get_unit_display_price_wot(){
        return this.get_all_prices(1).priceWithoutTax;
    }
}
Registries.Model.extend(Orderline, KGOrderline);


const KGPosGlobalState = (PosGlobalState) => class KGPosGlobalState extends PosGlobalState {
    _updateTableOrder(ordersResponseData, tableOrders) {
        console.log('ordersResponseData',ordersResponseData);
        console.log('tableOrders',tableOrders);
        const order = tableOrders.find(order => order.name === ordersResponseData.pos_reference || order.receipt_no === ordersResponseData.pos_reference);
        console.log('order',order);
        if (order != undefined){
            order.server_id = ordersResponseData.id;
            }
        return order;
    }
    _loadProductProduct(products) {
        const productMap = {};
        const productTemplateMap = {};
        const allowedProductIds = new Set();
        const allowedTemplateIds = new Set();

        // If no pricelists configured, load all products
        if (!this.pricelists || !this.pricelists.length) {
            return this._loadAllProducts(products);
        }

        let hasPricelistItems = false;
        for (let pricelist of this.pricelists) {
            if (!pricelist.items || !pricelist.items.length) {
                continue;
            }
            for (const item of pricelist.items) {
                hasPricelistItems = true;
                if (item.product_id) {
                    allowedProductIds.add(item.product_id[0]);
                } else if (item.product_tmpl_id) {
                    allowedTemplateIds.add(item.product_tmpl_id[0]);
                } else {
                    // If any generic item found, load all products
                    return this._loadAllProducts(products);
                }
            }
        }

        // If no pricelist items found at all, load all products
        if (!hasPricelistItems) {
            return this._loadAllProducts(products);
        }

        // Otherwise filter products by allowed ones
        const filteredProducts = products.filter(
            (p) => allowedProductIds.has(p.id) || allowedTemplateIds.has(p.product_tmpl_id[0])
        );

        const modelProducts = filteredProducts.map((product) => {
            product.pos = this;
            product.applicablePricelistItems = {};
            productMap[product.id] = product;
            productTemplateMap[product.product_tmpl_id[0]] =
                (productTemplateMap[product.product_tmpl_id[0]] || []).concat(product);
            return Product.create(product);
        });

        // Assign applicable pricelist items to each product
        for (let pricelist of this.pricelists) {
            for (const pricelistItem of pricelist.items) {
                if (pricelistItem.product_id) {
                    const correspondingProduct = productMap[pricelistItem.product_id[0]];
                    if (correspondingProduct) {
                        this._assignApplicableItems(pricelist, correspondingProduct, pricelistItem);
                    }
                } else if (pricelistItem.product_tmpl_id) {
                    const correspondingProducts = productTemplateMap[pricelistItem.product_tmpl_id[0]];
                    for (let correspondingProduct of (correspondingProducts || [])) {
                        this._assignApplicableItems(pricelist, correspondingProduct, pricelistItem);
                    }
                }
            }
        }

        this.db.add_products(modelProducts);
    }

    _loadAllProducts(products) {
        const modelProducts = products.map((product) => {
            product.pos = this;
            product.applicablePricelistItems = {};
            return Product.create(product);
        });
        this.db.add_products(modelProducts);
    }
 }

Registries.Model.extend(PosGlobalState, KGPosGlobalState);
});