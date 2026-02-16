odoo.define('kg_preview_attachement.legacy.DocumentViewer', function (require) {
    "use strict";
    
    var core = require('web.core');
    var Widget = require('web.Widget');
    var { hidePDFJSButtons } = require('@web/legacy/js/libs/pdfjs');
    
    var QWeb = core.qweb;
    
    var SCROLL_ZOOM_STEP = 0.1;
    var ZOOM_STEP = 0.5;
    
    var DocumentViewer = Widget.extend({
        template: "arv_DocumentViewer",
        events: {
            'click .o_download_btn': '_onDownload',
            'click .o_viewer_img': '_onImageClicked',
            'click .o_viewer_video': '_onVideoClicked',
            'click .move_next': '_onNext',
            'click .move_previous': '_onPrevious',
            'click .o_rotate': '_onRotate',
            'click .o_zoom_in': '_onZoomIn',
            'click .o_zoom_out': '_onZoomOut',
            'click .o_zoom_reset': '_onZoomReset',
            'click .o_close_btn, .o_viewer_img_wrapper': '_onClose',
            'click .o_print_btn': '_onPrint',
            'DOMMouseScroll .o_viewer_content': '_onScroll', // Firefox
            'mousewheel .o_viewer_content': '_onScroll', // Chrome, Safari, IE
            'keydown': '_onKeydown',
            'keyup': '_onKeyUp',
            'mousedown .o_viewer_img': '_onStartDrag',
            'mousemove .o_viewer_content': '_onDrag',
            'mouseup .o_viewer_content': '_onEndDrag'
        },
        /**
         * The documentViewer takes an array of objects describing attachments in
         * argument, and the ID of an active attachment (the one to display first).
         * Documents that are not of type image or video are filtered out.
         *
         * @override
         * @param {Array<Object>} attachments list of attachments
         * @param {integer} activeAttachmentID
         */
        init: function (parent, attachments, activeAttachmentID) {
            console.log('Initializing DocumentViewer with attachments:', attachments, 'and activeAttachmentID:', activeAttachmentID);
            this._super.apply(this, arguments);
            this.attachment = _.filter(attachments, function (attachment) {
                var match = attachment.type === 'url' ? attachment.url.match("(youtu|.png|.jpg|.gif)") : attachment.mimetype.match("(image|video|application/pdf|text)");
                if (match) {
                    attachment.fileType = match[1];
                    if (match[1].match("(.png|.jpg|.gif)")) {
                        attachment.fileType = 'image';
                    }
                    if (match[1] === 'youtu') {
                        var youtube_array = attachment.url.split('/');
                        var youtube_token = youtube_array[youtube_array.length - 1];
                        if (youtube_token.indexOf('watch') !== -1) {
                            youtube_token = youtube_token.split('v=')[1];
                            var amp = youtube_token.indexOf('&');
                            if (amp !== -1) {
                                youtube_token = youtube_token.substring(0, amp);
                            }
                        }
                        attachment.youtube = youtube_token;
                    }
                    return true;
                }
            });
            this.activeAttachment = _.findWhere(attachments, { id: activeAttachmentID });
            console.log('Active attachment set to:', this.activeAttachment);
            this.modelName = 'ir.attachment';
            this._reset();
        },
        /**
         * Open a modal displaying the active attachment
         * @override
         */
        start: function () {
            console.log('Starting DocumentViewer');
            this.$el.modal('show');
            this.$el.on('hidden.bs.modal', _.bind(this._onDestroy, this));
            this.$('.o_viewer_img').on("load", _.bind(this._onImageLoaded, this));
            this.$('[data-toggle="tooltip"]').tooltip({ delay: 0 });
            return this._super.apply(this, arguments);
        },
        /**
         * @override
         */
        destroy: function () {
            console.log('Destroying DocumentViewer');
            if (this.isDestroyed()) {
                return;
            }
            this.trigger_up('document_viewer_closed');
            this.$el.modal('hide');
            this.$el.remove();
            this._super.apply(this, arguments);
        },

        //--------------------------------------------------------------------------
        // Private
        //---------------------------------------------------------------------------

        /**
         * @private
         */
        _next: function () {
            console.log('Navigating to next attachment');
            var index = _.findIndex(this.attachment, this.activeAttachment);
            index = (index + 1) % this.attachment.length;
            this.activeAttachment = this.attachment[index];
            this._updateContent();
        },
        /**
         * @private
         */
        _previous: function () {
            console.log('Navigating to previous attachment');
            var index = _.findIndex(this.attachment, this.activeAttachment);
            index = index === 0 ? this.attachment.length - 1 : index - 1;
            this.activeAttachment = this.attachment[index];
            this._updateContent();
        },
        /**
         * @private
         */
        _reset: function () {
            console.log('Resetting DocumentViewer');
            this.scale = 1;
            this.dragStartX = this.dragstopX = 0;
            this.dragStartY = this.dragstopY = 0;
        },
        /**
         * Render the active attachment
         *
         * @private
         */
        _updateContent: function () {
            console.log('Updating content with active attachment:', this.activeAttachment);
            this.$('.o_viewer_content').html(QWeb.render('odx.DocumentViewer.Content', {
                widget: this
            }));
            if (this.activeAttachment.fileType === 'application/pdf') {
                hidePDFJSButtons(this.$('.o_viewer_content')[0]);
            }
            this.$('.o_viewer_img').on("load", _.bind(this._onImageLoaded, this));
            this.$('[data-toggle="tooltip"]').tooltip({ delay: 0 });
            this._reset();
        },
        /**
         * Get CSS transform property based on scale and angle
         *
         * @private
         * @param {float} scale
         * @param {float} angle
         */
        _getTransform: function (scale, angle) {
            console.log('Getting transform with scale:', scale, 'and angle:', angle);
            return 'scale3d(' + scale + ', ' + scale + ', 1) rotate(' + angle + 'deg)';
        },
        /**
         * Rotate image clockwise by provided angle
         *
         * @private
         * @param {float} angle
         */
        _rotate: function (angle) {
            console.log('Rotating image by angle:', angle);
            this._reset();
            var new_angle = (this.angle || 0) + angle;
            this.$('.o_viewer_img').css('transform', this._getTransform(this.scale, new_angle));
            this.$('.o_viewer_img').css('max-width', new_angle % 180 !== 0 ? $(document).height() : '100%');
            this.$('.o_viewer_img').css('max-height', new_angle % 180 !== 0 ? $(document).width() : '100%');
            this.angle = new_angle;
        },
        /**
         * Zoom in/out image by provided scale
         *
         * @private
         * @param {integer} scale
         */
        _zoom: function (scale) {
            console.log('Zooming image with scale:', scale);
            if (scale > 0.5) {
                this.$('.o_viewer_img').css('transform', this._getTransform(scale, this.angle || 0));
                this.scale = scale;
            }
            this.$('.o_zoom_reset').add('.o_zoom_out').toggleClass('disabled', scale === 1);
        },

        //--------------------------------------------------------------------------
        // Handlers
        //---------------------------------------------------------------------------

        /**
         * @private
         * @param {MouseEvent} e
         */
        _onClose: function (e) {
            console.log('Closing DocumentViewer');
            e.preventDefault();
            this.destroy();
        },
        /**
         * When popup close complete destroyed modal even DOM footprint too
         *
         * @private
         */
        _onDestroy: function () {
            console.log('DocumentViewer destroyed');
            this.destroy();
        },
        /**
         * @private
         * @param {MouseEvent} e
         */
        _onDownload: function (e) {
            console.log('Downloading attachment with ID:', this.activeAttachment.id);
            e.preventDefault();
            window.location = '/web/content/' + this.modelName + '/' + this.activeAttachment.id + '/' + 'datas' + '?download=true';
        },
        /**
         * @private
         * @param {MouseEvent} e
         */
        _onDrag: function (e) {
            console.log('Dragging image');
            e.preventDefault();
            if (this.enableDrag) {
                var $image = this.$('.o_viewer_img');
                var $zoomer = this.$('.o_viewer_zoomer');
                var top = $image.prop('offsetHeight') * this.scale > $zoomer.height() ? e.clientY - this.dragStartY : 0;
                var left = $image.prop('offsetWidth') * this.scale > $zoomer.width() ? e.clientX - this.dragStartX : 0;
                $image.css('top', $image.position().top + top);
                $image.css('left', $image.position().left + left);
                this.dragStartX = e.clientX;
                this.dragStartY = e.clientY;
            }
        },
        /**
         * @private
         * @param {MouseEvent} e
         */
        _onStartDrag: function (e) {
            console.log('Start dragging image');
            e.preventDefault();
            this.enableDrag = true;
            this.dragStartX = e.clientX;
            this.dragStartY = e.clientY;
        },
        /**
         * @private
         * @param {MouseEvent} e
         */
        _onEndDrag: function (e) {
            console.log('End dragging image');
            e.preventDefault();
            this.enableDrag = false;
        },
        /**
         * @private
         * @param {MouseEvent} e
         */
        _onImageClicked: function (e) {
            console.log('Image clicked');
            e.preventDefault();
            // Implement your image click logic here if needed
        },
        /**
         * @private
         * @param {MouseEvent} e
         */
        _onVideoClicked: function (e) {
            console.log('Video clicked');
            e.preventDefault();
            // Implement your video click logic here if needed
        },
        /**
         * @private
         * @param {MouseEvent} e
         */
        _onPrint: function (e) {
            console.log('Print button clicked');
            e.preventDefault();
            window.print();
        },
        /**
         * @private
         * @param {MouseEvent} e
         */
        _onZoomIn: function (e) {
            console.log('Zooming in');
            e.preventDefault();
            this._zoom(this.scale + ZOOM_STEP);
        },
        /**
         * @private
         * @param {MouseEvent} e
         */
        _onZoomOut: function (e) {
            console.log('Zooming out');
            e.preventDefault();
            this._zoom(Math.max(0.1, this.scale - ZOOM_STEP));
        },
        /**
         * @private
         * @param {MouseEvent} e
         */
        _onZoomReset: function (e) {
            console.log('Resetting zoom');
            e.preventDefault();
            this._zoom(1);
        },
        /**
         * @private
         * @param {KeyboardEvent} e
         */
        _onKeydown: function (e) {
            console.log('Key down event:', e);
            // Implement keyboard navigation if needed
        },
        /**
         * @private
         * @param {KeyboardEvent} e
         */
        _onKeyUp: function (e) {
            console.log('Key up event:', e);
            // Implement keyboard navigation if needed
        },
        /**
         * @private
         * @param {WheelEvent} e
         */
        _onScroll: function (e) {
            console.log('Scroll event:', e);
            e.preventDefault();
            var delta = e.originalEvent.deltaY || e.originalEvent.detail || e.originalEvent.wheelDelta;
            if (delta < 0) {
                this._zoom(this.scale + SCROLL_ZOOM_STEP);
            } else {
                this._zoom(Math.max(0.1, this.scale - SCROLL_ZOOM_STEP));
            }
        }
    });

    return DocumentViewer;
});
