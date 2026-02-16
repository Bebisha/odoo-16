odoo.define('kg_supplier_audit.customer_capa_template_form', function(require){
    "use strict";
    console.log("hhhhhhhhhhhhhhhhhh")
    var publicWidget = require('web.public.widget');
    var core = require('web.core');
    var ajax = require('web.ajax');
    var rpc = require('web.rpc');
    const Dialog = require('web.Dialog');
    var _t = core._t;

    publicWidget.registry.CustomerCapaTemplate = publicWidget.Widget.extend({
        selector: '#customer_capa_template',
        events: {
               'click .capa_approve_all': '_capaFinalSubmit',
               'click #hidden_box_btn': '_openWindow',
               'click .close_capa_line': '_closeWindow',
        },

        _capaFinalSubmit: async function (ev) {
            ev.preventDefault();
            var self = this;
            var $current = $(ev.currentTarget);
            var audit_id = $current.closest('.capa_approve_all').attr('audit');
            var values = {'audit_id': audit_id}

            ajax.jsonRpc(
                '/capa/status/approval', 'call', values
            ).then(function (json_data) {
             window.location.reload();
             });
          },

        _openWindow: async function (ev) {
            ev.preventDefault();
            var self = this;
            var $current = $(ev.currentTarget);
            var capa_line_id = $current.closest('#hidden_box_btn').attr('line');
            var line_class = '#hidden_box'+capa_line_id
            $(line_class).modal('show');

          },

        _closeWindow: async function (ev) {
            ev.preventDefault();
            var self = this;
            var $current = $(ev.currentTarget);
            var capa_line_id = $current.closest('.close_capa_line').attr('line');
            var line_class = '#hidden_box'+capa_line_id
            console.log("line_class", line_class)
            $(line_class).modal('hide');

          },
    });

//    $("#hidden_box_btn").on('click', function () {
//                    $('#hidden_box').modal('show');
//                });

//    $(".o_popup_btn_close").on('click', function () {
//                    $('#hidden_box').modal('hide');
//                });

});