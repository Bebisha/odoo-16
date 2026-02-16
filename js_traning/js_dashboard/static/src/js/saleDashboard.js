
/**@odoo-module */
const { Component, onMounted, useState } = owl;
import { registry } from "@web/core/registry";
const actionRegistry = registry.category("actions");
const rpc = require('web.rpc');
export class SaleDashboard extends Component {
    setup(){
        super.setup(...arguments);
        this.saleDashboard = useState({ data: [] })
        onMounted(()=>{
            this.loadData();
        })
    }
    loadData(){
        let self = this;
//        let arguments = 'your-arguments'
         rpc.query({
            model: 'sale.order',
            method: 'create_sale_order',
//            args:[arguments]
            }).then(function(data){
                self.saleDashboard.data = data;
        });
    }

}
SaleDashboard.template = "SaleDashboard";
actionRegistry.add("sale_dashboard_tag", SaleDashboard);