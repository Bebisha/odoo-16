/** @odoo-module alias=pos_lot_selection.pop_up */
    import AbstractAwaitablePopup from 'point_of_sale.AbstractAwaitablePopup';
    import Registries from 'point_of_sale.Registries';
    import PosComponent from 'point_of_sale.PosComponent';
    const NumberBuffer = require('point_of_sale.NumberBuffer');
    import { useListener } from "@web/core/utils/hooks";
    import { onChangeOrder, useBarcodeReader } from 'point_of_sale.custom_hooks';
    const { useState } = owl;
    export class WarningPopup extends AbstractAwaitablePopup{
        constructor(){
            super(...arguments);
        }
    }
    //Create products popup
    WarningPopup.template = 'WarningPopup';
       WarningPopup.defaultProps = {
           confirmText: 'Ok',
           cancelText: 'Cancel',
           title: 'Error LOT',
           body: '',
       };