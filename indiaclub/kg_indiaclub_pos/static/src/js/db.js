odoo.define('kg_indiaclub_pos.db', function (require) {
    "use strict";

var PosDB = require('point_of_sale.DB');

PosDB.include({
    _partner_search_string: function(partner){
        var str =  partner.name || '';
        if(partner.barcode){
            str += '|' + partner.barcode;
        }
        if(partner.address){
            str += '|' + partner.address;
        }
        if(partner.membership_no){
            str += '|' + partner.membership_no;
        }
        if(partner.status){
            str += '|' + partner.status;
        }
        if(partner.phone){
            str += '|' + partner.phone.split(' ').join('');
        }
        if(partner.mobile){
            str += '|' + partner.mobile.split(' ').join('');
        }
        if(partner.email){
            str += '|' + partner.email;
        }
        if(partner.vat){
            str += '|' + partner.vat;
        }
        if(partner.parent_name){
            str += '|' + partner.parent_name;
        }
        str = '' + partner.id + ':' + str.replace(':', '').replace(/\n/g, ' ') + '\n';
        return str;
    },
});

});