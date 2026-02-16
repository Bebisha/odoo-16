odoo.define('kg_sgs_application.duplicate_button_handler', function (require) {
    'use strict';

    const publicWidget = require('web.public.widget');
    const rpc = require('web.rpc');

    publicWidget.registry.DuplicateButtonHandler = publicWidget.Widget.extend({
        selector: '.duplicate-button',
        events: {
            'click': '_onDuplicateButtonClick',
        },
        _onDuplicateButtonClick: function (event) {
            const applicationId = $(event.currentTarget).data('id');
            this._duplicateApplication(applicationId);
        },
        _duplicateApplication: function (applicationId) {
            rpc.query({
                model: 'sgs.application',
                method: 'duplicate_application_rpc',
                args: [applicationId],
            }).then((response) => {
                alert('Form duplicated successfully!');
                window.location.href = `/booking/form?application_id=${response.duplicate_id}`;

            }).catch((error) => {
                console.error('Failed to duplicate form:', error);
                alert('Failed to duplicate the form. Please try again.');
            });
        },
    });

    return publicWidget.registry.DuplicateButtonHandler;
});
