odoo.define('kg_supplier_audit.supplier_capa_template_form', function(require){
    "use strict";
    var publicWidget = require('web.public.widget');
    var core = require('web.core');
    var ajax = require('web.ajax');
    var rpc = require('web.rpc');
    const Dialog = require('web.Dialog');
    var _t = core._t;

    publicWidget.registry.SupplierCapaTemplate = publicWidget.Widget.extend({
        selector: '#supplier_capa_template',
        events: {
               'change #supplier_doc': '_uploadDocument',
               'click .submit_capa_line': '_submitCapaLine',
               'click .close_capa_line': '_closeWindow',
               'click .capa_final_submit': '_capaFinalSubmit',
               'click #hidden_box_btn': '_openWindow',
        },

        DataSave: async function(capa_line_id) {
            var self = this;
            var line_class = '#supplier_capa_form_'+capa_line_id
            var form = $(line_class);
            var values = {};
            var serialize_form = form.serializeArray();

            let root_cause = serialize_form[2]['value']
            let corrective_action = serialize_form[3]['value']
            let responsibility = serialize_form[4]['value']
            let date_implementation = serialize_form[5]['value']
            values['root_cause'] = root_cause
            values['corrective_action'] = corrective_action
            values['responsibility'] = responsibility
            values['date_implementation'] = date_implementation
            values['capa_line_id'] = capa_line_id
            return new Promise(function(resolve, reject) {
                resolve(values);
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

        _submitCapaLine: async function (ev) {
            ev.preventDefault();
            var self = this;
            var $current = $(ev.currentTarget);
            var capa_line_id = $current.closest('.submit_capa_line').attr('line');
            var line_class = '#hidden_box'+capa_line_id
            $(line_class).modal('hide');
            var values = await self.DataSave(capa_line_id);
            console.log("values", values)
            ajax.jsonRpc(
                '/val/upload', 'call', values
            ).then(function (json_data) {
             window.location.reload();
             });
          },

        _capaFinalSubmit: async function (ev) {
            ev.preventDefault();
            var self = this;
            var $current = $(ev.currentTarget);
            var audit_id = $current.closest('.capa_final_submit').attr('audit');
            var values = {'audit_id': audit_id}

            ajax.jsonRpc(
                '/audit/final/submit', 'call', values
            ).then(function (json_data) {
             window.location.reload();
             });
          },

        image_data: function(id_name) {
            return new Promise(function(resolve, reject) {
            var self = this;
            var image_input = '';
            if (id_name != null) {
               var file = id_name.files[0];
               if (file) {
                    var reader = new FileReader();
                    var h = reader.readAsDataURL(file);
                    reader.onload = () => {
//                            image_input = reader.result.replace(/^data:image\/(png|jpg|jpeg|pdf);base64,/, '');
                            resolve(image_input);
                        }
                    } else {
                        resolve(image_input);
                    }
                } else {
                    resolve(image_input);
                }
            });
        },

        image_data_pdf: function(id_name) {
            return new Promise(function(resolve, reject) {
                var self = this;
                var image_input = '';
                if (id_name != null) {
                    var file = id_name.files[0];
                    if (file) {
                        var reader = new FileReader();
                        var h = reader.readAsDataURL(file);
                        reader.onload = () => {
                            var image_input = reader.result.replace(/^data:(application\/pdf|image\/(png|jpg|jpeg));base64,/, '');
                            console.log("document=", image_input)
                            resolve(image_input);
                        }
                    } else {
                        resolve(image_input);
                    }
                } else {
                    resolve(image_input);
                }
            });
        },

        convert_to_binary: function(file_val) {
            return new Promise(function(resolve, reject) {
                var self = this;
                var image_input = '';
                if (file_val != null) {
                    var file = file_val;
                    if (file) {
                        var reader = new FileReader();
                        var h = reader.readAsDataURL(file);
                        reader.onload = () => {
                            var image_input = reader.result.replace(/^data:(application\/pdf|image\/(png|jpg|jpeg));base64,/, '');
                            console.log("document=", image_input)
                            resolve(image_input);
                        }
                    } else {
                        resolve(image_input);
                    }
                } else {
                    resolve(image_input);
                }
            });
        },

         _uploadDocument: async function (ev) {
            var self = this;
            var $current = $(ev.currentTarget);
            var supplier_doc = $current.closest('#supplier_doc').val();
            var capa_line_id = $current.closest('#supplier_doc').attr('line');
            var files = ev.target.files
            var values = [];
            for (var i = 0; i < files.length; i++) {
                var doc_val = await self.convert_to_binary(files[i]);
                var file = files[i];
                var file_name = file.name;
                var file_type = file.type;

                var vals = {'supplier_doc':doc_val,
                        'doc_name': file_name,
                        'doc_type': file_type,
                }
                values.push(vals);
            }
            console.log("values",values)

//            fetch('/upload_documents', {
//                method: 'POST',
//                body: formData
//            }).then(response => {
//                // Handle response as needed
//            }).catch(error => {
//                console.error('Error:', error);
//            });



//            var doc_val = await self.image_data_pdf(ev.target);

//            console.log("doc_val", doc_val)
//            var values = {'supplier_doc': doc_val,'doc_name': ev.target.files[0].name,
//                        'doc_type': ev.target.files[0].type,

//            'capa_line_id': capa_line_id}
            ajax.jsonRpc(
                '/doc/upload', 'call', {'values': values, 'capa_line_id': capa_line_id}
            ).then(function (json_data) {
             });

        },

    });

//    $("#hidden_box_btn").on('click', function () {
//                    $('#hidden_box').modal('show');
//                });

//    $(".o_popup_btn_close").on('click', function () {
//                    $('#hidden_box').modal('hide');
//                });

});