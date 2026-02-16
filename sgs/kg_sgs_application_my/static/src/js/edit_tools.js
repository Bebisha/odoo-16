/* @odoo-module */
import { publicWidget } from "@web/legacy/js/public/public_widget";
import { loadWysiwygFromTextarea } from "@web_editor/js/frontend/loadWysiwygFromTextarea";


publicWidget.registry.Project = publicWidget.Widget.extend({

    selector: '.offer_head',
    start: function () {

        var self = this;
        var $offerHead = $('.offer_head');

        if ($offerHead.length === 0) {
            return this._super.apply(this, arguments);
        }

        $('textarea.o_wysiwyg_loader').toArray().forEach((textarea) => {
            var $textarea = $(textarea);
            var $form = $textarea.closest('form');

            var options = {
                toolbarTemplate: 'web_editor.toolbar',
                toolbarOptions: {
                    showColors: false,
                    showFontSize: false,
                    showHistory: true,
                    showHeading1: false,
                    showHeading2: false,
                    showHeading3: false,
                },
                resizable: true,
                userGeneratedContent: true,
                height: 100,
            };

            loadWysiwygFromTextarea(self, $textarea[0], options).then(wysiwyg => {
                $form.find('.note-editable').find('img.float-start').removeClass('float-start');
            }).catch(error => {
                console.error('Error loading WYSIWYG:', error);
            });
        });

        return this._super.apply(this, arguments);
    },
});

$(document).ready(function () {
    console.log("Document is ready. Checking widget initialization.");
    publicWidget.registry.Project;
});