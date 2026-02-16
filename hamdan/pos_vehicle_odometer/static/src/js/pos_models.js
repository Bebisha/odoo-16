odoo.define("pos_vehicle_odometer.models", function (require) {
    "use strict";

    const { Order } = require('point_of_sale.models');
    const { Payment } = require('point_of_sale.models');
    const Registries = require('point_of_sale.Registries');

    const VehicleModel = (Order) => class VehicleModel extends Order {
           set_vehicle_info(info) {
               this.vehicleInfo = info;
           }
           get_vehicle_info() {
               return this.vehicleInfo
           }

           export_as_JSON() {
                const json = super.export_as_JSON(...arguments);
                const vehicleInfo = this.get_vehicle_info()
                if (vehicleInfo) {
                    json.pos_v_name = vehicleInfo;
                }
                return json;
            }

            init_from_JSON(json) {
                super.init_from_JSON(...arguments);
                this.vehicleInfo = json.pos_v_name;
            }
        }

    const VehiclePayment = (Payment) => class VehiclePayment extends Payment {
        constructor(obj, options) {
            super(...arguments);
            this.vehicleInfo = this.vehicleInfo || null;
        }
        export_as_JSON() {
            const json = super.export_as_JSON(...arguments);
            const vehicleInfo = this.order.get_vehicle_info()
            if (vehicleInfo) {
                json.pos_v_name = vehicleInfo;
            }
            return json;
        }

        init_from_JSON(json) {
            super.init_from_JSON(...arguments);
            this.vehicleInfo = json.pos_v_name;
        }
    }

    Registries.Model.extend(Order, VehicleModel);
    Registries.Model.extend(Payment, VehiclePayment);
});
