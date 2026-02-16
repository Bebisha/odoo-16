odoo.define('pos_cashier.employees', function (require) {
"use strict";
var { PosGlobalState, Order } = require('point_of_sale.models');
const Registries = require('point_of_sale.Registries');


const PosHrPosGlobalState = (PosGlobalState) => class PosHrPosGlobalState extends PosGlobalState {
     get_salesperson_id(){
//            // reset the salesperson to the current user if session is new
            if (this.db.load('pos_session_id') !== this.pos_session.id) {
                this.set_salesperson_id(this.employee);
            }
            console.log(this.get_order())
            return this.get_order().salesperson || this.db.get_salesperson_id() || this.employee;
        }
        set_salesperson_id(employee){
        this.salesperson = employee;
        const selectedOrder = this.get_order();
        if (selectedOrder && !selectedOrder.get_orderlines().length) {
            // Order without lines can be considered to be un-owned by any employee.
            // We set the cashier on that order to the currently set employee.
            selectedOrder.salesperson = employee;
        }
        }
}
Registries.Model.extend(PosGlobalState, PosHrPosGlobalState);

});
