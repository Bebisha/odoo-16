odoo.define('kg_sgs_application.profile_editor', function (require) {
    'use strict';

    const publicWidget = require('web.public.widget');
    const wysiwygLoader = require('web_editor.loader');
    const rpc = require('web.rpc');

    publicWidget.registry.websiteProfileEditor = publicWidget.Widget.extend({
        selector: '.o_wprofile_editor_form',

        start: async function () {
            console.log('[WYSIWYG] Widget started');
            const def = this._super.apply(this, arguments);

            const $textarea = this.$('textarea.o_wysiwyg_loader');
            if (!$textarea.length) {
                console.warn('[WYSIWYG] No WYSIWYG textareas found');
                return def;
            }

            const userId = parseInt(this.$('input[name="user_id"]').val() || 0);
            console.log('[WYSIWYG] User ID:', userId);

            let recordContent = '';
            try {
                recordContent = await rpc.query({
                    model: 'res.users',
                    method: 'get_website_description',
                    args: [[userId]],
                }) || '';
                console.log('[WYSIWYG] Loaded content:', recordContent);
            } catch (err) {
                console.error('[WYSIWYG] RPC failed:', err);
            }

            try {
                this._wysiwyg = await wysiwygLoader.loadFromTextarea(this, $textarea[0], {
                    recordInfo: {
                        res_model: 'res.users',
                        res_id: userId,
                        context: {} // Don't include user session context to avoid 'uid' error
                    },
                    value: recordContent,
                    resizable: true,
                    userGeneratedContent: true,
                });
                console.log('[WYSIWYG] Editor loaded successfully');
            } catch (err) {
                console.error('[WYSIWYG] Failed to load editor:', err);
            }

            return Promise.all([def]);
        },
    });
});
