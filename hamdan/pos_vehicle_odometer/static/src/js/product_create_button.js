odoo.define('pos_vehicle_odometer.product_create_button', function(require) {
   'use strict';
    const PosComponent = require('point_of_sale.PosComponent');
    const ProductScreen = require('point_of_sale.ProductScreen');
    const { useListener } = require("@web/core/utils/hooks");
    const Registries = require('point_of_sale.Registries');
    const ajax = require('web.ajax');


   class ProductCreateButton extends PosComponent {
        setup() {
            super.setup();
            useListener('click', this.onClick);
        }
         async onClick() {
            var self = this;
            const {
                confirmed,
                payload
            } = await this.showPopup('ProductCreatePopup', {
                title: this.env._t('Enter the Vehicle Data'),
                body: this.env._t('You can enter the Vehicle data.'),
            });
            if (confirmed) {
                var order = this.env.pos.get_order();
                order.set_vehicle_info(payload[1] + ' '+  payload[2])
                 if (!order.partner){
                 return this.showPopup('ErrorPopup', {
                          title: _('Customer'),
                           body: this.env._t('Please Select Customer'),

                        });
                    }

                var vehicle_name = payload[1];
                var vehicle_odometer = payload[3];
                var vehicle_number = payload[2];
                var dotvalue = payload[6];
                var serial = payload[7];
//                var order = this.env.pos.get_order();
                var partner_available = true

                var mobile = order.partner.mobile;
                if ( order.partner == null ) {
                    var partner_available = false;
                }
                if ( partner_available == true)
                {
                    var customer = order.partner.id
                    if (!vehicle_name){
                        return this.showPopup('ErrorPopup', {
                          title: _('Name'),
                          body: this.env._t('Vehicle Name is Required')
                        });
                    }
//                    if (!vehicle_odometer){
//                        return this.showPopup('ErrorPopup', {
//                          title: _('Vehicle Odometer is Required'),
//                        });
//                    }
//                    if (!dotvalue){
//                        return this.showPopup('ErrorPopup', {
//                          title: _('DOT is Required'),
//                        });
//                    }
                    if (mobile == false){
                        return this.showPopup('ErrorPopup', {
                          title: _('Customer Mobile is Required'),
                        });
                    }
//                    order.addOrderVno(vehicle_number)
                    order.pos_v_name = vehicle_name;
                    order.pos_v_no = vehicle_number;
                    ajax.jsonRpc('/create_vehicle_data', 'call', {
                        'vehicle_name': vehicle_name,
                        'vehicle_odometer': vehicle_odometer,
                        'customer': customer,
                        'vehicle_number': vehicle_number,

                    }).then(function(response) {});
                }
                else
                {
                    return this.showPopup('ErrorPopup', {
                      title: _('Please select a Customer before confirming'),
                    });
                }

           }
        }
    }
    ProductCreateButton.template = 'ProductCreateButton';
    ProductScreen.addControlButton({
        component: ProductCreateButton,
        condition: function() {
            return this;
        },
        position: ['before', 'SetPricelistButton'],
    });

    Registries.Component.add(ProductCreateButton);

    return ProductCreateButton;
});