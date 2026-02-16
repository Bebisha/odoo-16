odoo.define('kg_preview_attachement.many2many_attachment_preview_widget', function (require) {
    "use strict";

    var AbstractField = require('web.AbstractField');
    var core = require('web.core');
    var registry = require('web.field_registry');
    var DocumentViewer = require('kg_preview_attachement.legacy.DocumentViewer');

    var _t = core._t;
    var _lt = core._lt;
    var qweb = core.qweb;

    /**
     * Widget to upload or delete one or more files at the same time.
     */
    var FieldMany2ManyAttachmentPreview = AbstractField.extend({
        template: "FieldBinaryFileUploader",
        template_files: "FieldAttachmentFileUploader.files",
        supportedFieldTypes: ['many2many'],
        fieldsToFetch: {
            name: {type: 'char'},
            mimetype: {type: 'char'},
        },
        events: {
            'click .o_attach': '_onAttach',
            'click .o_attachment_delete': '_onDelete',
            'change .o_input_file': '_onFileChanged',
            'click .o_attachment_wrap': '_previewAttachment',
        },
        /**
         * @constructor
         */
        init: function () {
            this._super.apply(this, arguments);

            if (this.field.type !== 'many2many' || this.field.relation !== 'ir.attachment') {
                var msg = _t("The type of the field '%s' must be a many2many field with a relation to 'ir.attachment' model.");
                throw _.str.sprintf(msg, this.field.string);
            }

            this.uploadedFiles = {};
            this.uploadingFiles = [];
            this.fileupload_id = _.uniqueId('oe_fileupload_temp');
            this.accepted_file_extensions = (this.nodeOptions && this.nodeOptions.accepted_file_extensions) || this.accepted_file_extensions || '*';
            $(window).on(this.fileupload_id, this._onFileLoaded.bind(this));

            this.metadata = {};
            console.log("FieldMany2ManyAttachmentPreview initialized.");
        },

        destroy: function () {
            this._super();
            $(window).off(this.fileupload_id);
            console.log("FieldMany2ManyAttachmentPreview destroyed.");
        },

        //--------------------------------------------------------------------------
        // Private
        //--------------------------------------------------------------------------

        /**
         * Compute the URL of an attachment.
         *
         * @private
         * @param {Object} attachment
         * @returns {string} URL of the attachment
         */
        _getFileUrl: function (attachment) {
            var url = '/web/content/' + attachment.id;
            console.log("Generated file URL: ", url);
            return url;
        },

        /**
         * Process the field data to add some information (url, etc.).
         *
         * @private
         */
        _generatedMetadata: function () {
            var self = this;
            console.log("Generating metadata...");
            _.each(this.value.data, function (record) {
                self.metadata[record.id] = {
                    allowUnlink: self.uploadedFiles[record.data.id] || false,
                    url: self._getFileUrl(record.data),
                };
            });
            console.log("Metadata generated: ", self.metadata);
        },

        /**
         * @private
         * @override
         */
        _render: function () {
            console.log("Rendering field...");
            this._generatedMetadata();
            this.$('.oe_placeholder_files, .o_attachments')
                .replaceWith($(qweb.render(this.template_files, {
                    widget: this,
                })));
            this.$('.oe_fileupload').show();

            this.$('.o_image[data-mimetype^="image"]').each(function () {
                var $img = $(this);
                if (/gif|jpe|jpg|png/.test($img.data('mimetype')) && $img.data('src')) {
                    $img.css('background-image', "url('" + $img.data('src') + "')");
                }
            });
            console.log("Field rendered.");
        },

        //--------------------------------------------------------------------------
        // Handlers
        //--------------------------------------------------------------------------

        /**
         * @private
         */
        _onAttach: function () {
            console.log("Attach button clicked.");
            this.$('.o_input_file').click();
        },

        /**
         * @private
         * @param {MouseEvent} ev
         */
        _onDelete: function (ev) {
            ev.preventDefault();
            ev.stopPropagation();

            console.log("Delete button clicked for file ID: ", $(ev.currentTarget).data('id'));
            var fileID = $(ev.currentTarget).data('id');
            var record = _.findWhere(this.value.data, {res_id: fileID});
            if (record) {
                this._setValue({
                    operation: 'FORGET',
                    ids: [record.id],
                });
                var metadata = this.metadata[record.id];
                if (!metadata || metadata.allowUnlink) {
                    this._rpc({
                        model: 'ir.attachment',
                        method: 'unlink',
                        args: [record.res_id],
                    }).then(function() {
                        console.log("Attachment deleted: ", record.res_id);
                    });
                }
            }
        },

        /**
         * @private
         * @param {Event} ev
         */
        _onFileChanged: function (ev) {
            ev.stopPropagation();

            console.log("File input changed.");
            var files = ev.target.files;
            var attachment_ids = this.value.res_ids;

            if(files.length === 0) {
                console.log("No files selected.");
                return;
            }

            _.each(files, function (file) {
                var record = _.find(self.value.data, function (attachment) {
                    return attachment.data.name === file.name;
                });
                if (record) {
                    var metadata = self.metadata[record.id];
                    if (!metadata || metadata.allowUnlink) {
                        attachment_ids = _.without(attachment_ids, record.res_id);
                        self._rpc({
                            model: 'ir.attachment',
                            method: 'unlink',
                            args: [record.res_id],
                        }).then(function() {
                            console.log("Existing attachment replaced: ", record.res_id);
                        });
                    }
                }
                self.uploadingFiles.push(file);
            });

            this._setValue({
                operation: 'REPLACE_WITH',
                ids: attachment_ids,
            });

            this.$('form.o_form_binary_form').submit();
            this.$('.oe_fileupload').hide();
            ev.target.value = "";
            console.log("Files submitted for upload.");
        },

        /**
         * @private
         */
        _onFileLoaded: function () {
            var self = this;
            console.log("Files loaded.");
            var files = Array.prototype.slice.call(arguments, 1);
            this.uploadingFiles = [];

            var attachment_ids = this.value.res_ids;
            _.each(files, function (file) {
                if (file.error) {
                    self.displayNotification({ title: _t('Uploading Error'), message: file.error, type: 'danger' });
                    console.error("File upload error: ", file.error);
                } else {
                    attachment_ids.push(file.id);
                    self.uploadedFiles[file.id] = true;
                    console.log("File uploaded successfully: ", file.id);
                }
            });

            this._setValue({
                operation: 'REPLACE_WITH',
                ids: attachment_ids,
            });
        },

        _previewAttachment: function(ev) {
            ev.stopPropagation();
            ev.preventDefault();
            var self = this;
            var activeAttachmentID = $(ev.currentTarget).data('id');
            console.log("Previewing attachment ID: ", activeAttachmentID);
            this._rpc({
                model: 'ir.attachment',
                method: 'read_as_sudo',
                kwargs: {
                    domain: [['id', 'in', this.value.res_ids]],
                    fields: ['id', 'mimetype', 'index_content'],
                },
            }).then(result => {
                console.log("Attachments read: ", result);
                this.attachments = result.map(r => {
                    return {
                        id: r.id,
                        mimetype: r.mimetype,
                        fileType: r.index_content
                    }
                });
                var attachmentViewer = new DocumentViewer(this, this.attachments, activeAttachmentID);
                attachmentViewer.appendTo($('body'));
                console.log("Document viewer opened.");
            })
        }
    });

    registry.add("many2many_attachment_preview", FieldMany2ManyAttachmentPreview);

});
