odoo.define('pos_cashier.SalesPersonName', function(require) {
    'use strict';

    const PosComponent = require('point_of_sale.PosComponent');
    const Registries = require('point_of_sale.Registries');
    const useSelectEmployee = require('pos_cashier.useSelectEmployee');

    var core = require('web.core');
    var rpc = require('web.rpc');

    class SalesPersonName extends PosComponent {
        constructor() {
            super(...arguments);
            const { selectEmployee, askPin } = useSelectEmployee();
            this.askPin = askPin;
            this.selectEmployee = selectEmployee;
        }

        get salesperson() {
            const salesperson = this.env.pos.get_salesperson_id();
            if (salesperson) {
                return salesperson.name;
            } else {
                return '';
            }

        }

        async selectSalesPerson() {
            if (!this.env.pos.config.module_pos_hr) return;
            console.log(this.env.pos)

            const list = this.env.pos.employees
                .filter((employee) => employee.id !== this.env.pos.get_salesperson_id.id)
                .map((employee) => {
                    return {
                        id: employee.id,
                        item: employee,
                        label: employee.name,
                        isSelected: false,
                    };
                });
                let {confirmed, payload: employee} = await this.showPopup('SelectionPopup', {
                    title: this.env._t('Change Salesman'),
                    list: list,
                });
            if (employee) {
                this.env.pos.set_salesperson_id(employee);
            }
            if (!confirmed) {
                    return;
                }

            if (employee && employee.pin) {
                 employee = await this.askPin(employee);
            }
            this.getSalespersonName();
        }

        async getSalespersonName(){
             var user = this.env.pos.get_salesperson_id() || this.pos.user;
             var configuration_id = this.env.pos.config_id;
             var pos_session_id = this.env.pos.pos_session.id
             if(user){
                var self=this;
             rpc.query({
                     model: 'pos.order',
                     method: 'get_salesperson',
                     args: [user, configuration_id, pos_session_id],
                 });
                 return user.name;
             }else{
                 return "";
             }
        }
    }
    SalesPersonName.template = 'SalesPersonName';

    Registries.Component.add(SalesPersonName);

    return SalesPersonName;
});
