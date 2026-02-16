/**@odoo-module */
const { Component, useState } = owl;
import { registry } from "@web/core/registry";
const actionRegistry = registry.category("actions");
const rpc = require('web.rpc');

export class SaleDashboard extends Component {
    constructor() {
        super(...arguments);
        this.saleDashboard = useState({ data: [] });
        this.loadData();
    }

    async loadData() {
        const data = await rpc.query({
            model: 'sale.order',
            method: 'create_sale_order',
        });
        this.saleDashboard.data = data;
        this.saleDashboard.searchData = data;
    }

    async viewDraftStatusValues() {
        const data = await rpc.query({
            model: 'sale.order',
            method: 'get_draft_sale_orders',
        });
        this.saleDashboard.data = data;
        this.saleDashboard.searchData = data;
    }
    async viewSentSaleOrders() {
        const data = await rpc.query({
            model: 'sale.order',
            method: 'get_sent_sale_orders',
        });
        this.saleDashboard.data = data;
        this.saleDashboard.searchData = data;
    }

    async viewAllSaleOrders() {
        const data = await rpc.query({
            model: 'sale.order',
            method: 'get_sale_sale_orders',
        });
        this.saleDashboard.data = data;
        this.saleDashboard.searchData = data;
    }
    async searchOrders(event) {
        const query = event.target.value.trim();
        if (!query) {
            this.saleDashboard.data = this.saleDashboard.searchData;
            return;
        }

        const filteredData = this.saleDashboard.searchData.filter(order =>
            (order.name || '').toString().toLowerCase().includes(query.toLowerCase()) ||
            (order.partner_id[1] || '').toString().toLowerCase().includes(query.toLowerCase()) ||
            (order.user_id[1] || '').toString().toLowerCase().includes(query.toLowerCase()) ||
            (order.state || '').toString().toLowerCase().includes(query.toLowerCase())
        );
        this.saleDashboard.data = filteredData;
    }
    deleteRow(order) {
        return async function(event) {
            event.preventDefault();

           if (order.state == 'sale') {
                alert('Sale order cannot delete that has already in confirmed!');
                return;
            }
           else{
                if (confirm("Are you sure to delete this order?")) {
                    const r = await rpc.query({
                        model: 'sale.order',
                        method: 'delete_sale_orders',
                        args: [order],
                    }).then((order) => {
                        console.log('Deleted:', order);
                        this.loadData();
                    });
                    console.log('ddggrrrrrg',r);
                }
           }
            this.saleDashboard.data = this.saleDashboard.data.filter(order => order.id !== order);
        this.saleDashboard.deleteRow = order;

        }
    }
     async viewSaleOrder(order) {

            const saleOrderFormView = await rpc.query({
                model: 'sale.order',
                method: 'show_sale_order_form',
                args: [order.id],
            });
            console.log('Sale Order Form View:', saleOrderFormView);
            window.open(`/web#id=${saleOrderFormView.res_id}&view_type=form&model=sale.order`, '_blank');
//            window.open(`/klystron10-b250m-d2v:8023/web#id=31&menu_id=198&cids=1&action=324&model=sale.order&view_type=form`, '_blank');

    }
    async editClientOrderRef(order) {
        const newClientOrderRef = prompt("Enter new Client Order Ref:", order.client_order_ref);
        if (newClientOrderRef !== null) {
            order.client_order_ref = newClientOrderRef;
            await rpc.query({
                model: 'sale.order',
                method: 'update_client_order_ref',
                args: [order.id, newClientOrderRef],
            });
        }
    }


}

SaleDashboard.template = "SaleDashboard";
actionRegistry.add("sale_dashboard_tag", SaleDashboard);
