/**@odoo-module */
const { Component, useState } = owl;
import { registry } from "@web/core/registry";
const actionRegistry = registry.category("actions");
const rpc = require('web.rpc');

export class SaleDashboard extends Component {
    constructor() {
        super(...arguments);
        this.saleDashboard = useState({ data: [] });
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

    async viewAllSaleOrders() {
        const data = await rpc.query({
            model: 'sale.order',
            method: 'get_sale_sale_orders',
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

}

SaleDashboard.template = "SaleDashboard";
actionRegistry.add("sale_dashboard_tag", SaleDashboard);
