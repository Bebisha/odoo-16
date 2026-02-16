/**@odoo-module */
const { Component, useState } = owl;
import { registry } from "@web/core/registry";
const actionRegistry = registry.category("actions");
const rpc = require('web.rpc');

export class SaleDashboard extends Component {
    constructor() {
        super(...arguments);
        this.saleDashboard = useState({ data: [] , columns: []});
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





//      async searchOrders(event) {
//        const query = event.target.value.trim();
//        const selectedColumn = this.$refs.selectColumn.value;
//
//        if (!query) {
//            this.saleDashboard.data = this.saleDashboard.searchData;
//            return;
//        }
//
//        const filteredData = this.saleDashboard.searchData.filter(order =>
//            (order[selectedColumn] || '').toString().toLowerCase().includes(query.toLowerCase())
//        );
//        this.saleDashboard.data = filteredData;
//    }
//    deleteRow(order) {
//        return async function(event) {
//            event.preventDefault();
//
//           if (order.state == 'sale') {
//                alert('Sale order cannot delete that has already in confirmed!');
//                return;
//            }
//           else{
//                if (confirm("Are you sure to delete this order?")) {
//                    const r = await rpc.query({
//                        model: 'sale.order',
//                        method: 'delete_sale_orders',
//                        args: [order],
//                    }).then((order) => {
//                        console.log('Deleted:', order);
//                        this.loadData();
//                    });
//                    console.log('ddggrrrrrg',r);
//                }
//           }
//            this.saleDashboard.data = this.saleDashboard.data.filter(order => order.id !== order);
//        this.saleDashboard.deleteRow = order;
////            this.saleDashboard.data = this.saleDashboard.data.filter(order => order.id !== orderId);
////            this.saleDashboard.searchData = this.saleDashboard.searchData.filter(order => order.id !== order);
//        }
//    }

//      deleteRow(order) {
//           return async function(event) {
//            event.preventDefault();
//        console.log('Deleting sale orders...',order);
//            const data = await rpc.query({
//            model: 'sale.order',
//            method: 'delete_sale_orders',
//            args = [order],
//         }).then((order) => {
//                        console.log('Deleted:', order);
//                        this.loadData();
//                    });
////        updatedData = this.saleDashboard.data.filter(order => order.id !== order);
//        this.saleDashboard.data = data;
//        this.saleDashboard.deleteRow = data;
//        }
//}
}

SaleDashboard.template = "SaleDashboard";
actionRegistry.add("sale_dashboard_tag", SaleDashboard);
