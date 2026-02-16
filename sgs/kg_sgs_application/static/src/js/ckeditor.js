odoo.define('kg_sgs_application.ck_editor_init', function (require) {
    'use strict';

    var publicWidget = require('web.public.widget');

    publicWidget.registry.CKEditorInit = publicWidget.Widget.extend({
        selector: '#content_textarea',
        start: function () {
            var self = this;

            // Check if CKEditor is available
            if (window.CKEDITOR) {
                // Initialize CKEditor on the textarea
                CKEDITOR.replace('content_textarea', {
                    height: 300,
                    removePlugins: 'elementspath',
                    resize_enabled: false,

                    toolbar: [
                        { name: 'document', items: ['Source', '-', 'Preview', 'Print'] },
                        { name: 'clipboard', items: ['Cut', 'Copy', 'Paste', 'PasteText', 'PasteFromWord', '-', 'Undo', 'Redo'] },
                        { name: 'editing', items: ['Find', 'Replace', '-', 'SelectAll'] },
                        { name: 'basicstyles', items: ['Bold', 'Italic', 'Underline', 'Strike', 'Subscript', 'Superscript', '-', 'RemoveFormat'] },
                        { name: 'paragraph', items: ['NumberedList', 'BulletedList', '-', 'Outdent', 'Indent', '-', 'Blockquote', 'CreateDiv', '-', 'JustifyLeft', 'JustifyCenter', 'JustifyRight', 'JustifyBlock'] },
                        { name: 'links', items: ['Link', 'Unlink', 'Anchor'] },
                        { name: 'insert', items: ['Image', 'Table', 'HorizontalRule', 'SpecialChar', 'PageBreak', 'Iframe', 'MediaEmbed'] },
                        { name: 'styles', items: ['Styles', 'Format', 'Font', 'FontSize'] },
                        { name: 'colors', items: ['TextColor', 'BGColor'] },
                        { name: 'tools', items: ['Maximize', 'ShowBlocks'] }

                    ]
                });

                // On form submit, update textarea value from CKEditor content
                this.$el.closest('form').on('submit', function () {
                    for (var instanceName in CKEDITOR.instances) {
                        CKEDITOR.instances[instanceName].updateElement();
                    }
                });
            } else {
                console.error('CKEditor not loaded. Make sure ckeditor.js is included in assets.');
            }

            return this._super.apply(this, arguments);
        }
    });
});
