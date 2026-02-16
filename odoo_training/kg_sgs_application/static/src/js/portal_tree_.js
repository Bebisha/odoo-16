/** Assuming this script is placed within the Odoo JS file using odoo.define */
odoo.define('kg_sgs_application.updateEngineer', function (require) {
    "use strict";

    const Widget = require('web.Widget');
    const ajax = require('web.ajax');

    const UpdateEngineerWidget = Widget.extend({
        /**
         * Start the widget and bind events.
         */
        _start: function () {
            console.log('_start function called');

            // Binding change event for the select element with .sce-select class
            $(document).on('change', '.sce-select', this._onEngineerChange.bind(this));
            $(document).on('change', '.payment-state-select', this._onPaymentStateChange.bind(this));
            // Bind the button click event for document download
            $(document).on('click', '.download-docs-btn', this.downloadDocuments.bind(this));
        },

        /**
         * Handle the change event for the engineer selection dropdown.
         */
        _onEngineerChange: function (event) {
            console.log('Change event triggered for sce-select');

            const $target = $(event.currentTarget); // Get the element that triggered the event
            const selectedEngineerId = $target.val(); // Get the selected value from the dropdown
            const applicationId = $target.data('id'); // Get the application ID from data-id attribute

            if (selectedEngineerId && applicationId) {
                // Make an AJAX request to update the engineer
                ajax.jsonRpc('/update/engineer', 'call', {
                    application_id: applicationId,
                    engineer_id: selectedEngineerId,
                }).then(function (response) {
                    if (response.success) {
                        console.log('Engineer updated successfully');
                    } else {
                        console.error('Failed to update engineer');
                    }
                }).catch(function (error) {
                    console.error('Error updating engineer:', error);
                });
            }
        },

        _onPaymentStateChange: function (event) {
            console.log('Change event triggered for payment state');

            const $target = $(event.currentTarget);
            const selectedPaymentState = $target.val();
            const applicationId = $target.data('id');

            if (selectedPaymentState && applicationId) {
                // Make an AJAX request to update the payment state
                ajax.jsonRpc('/update/payment_state', 'call', {
                    application_id: applicationId,
                    payment_state: selectedPaymentState,
                }).then(function (response) {
                    if (response.success) {
                        console.log('Payment state updated successfully');
                    } else {
                        console.error('Failed to update payment state');
                    }
                }).catch(function (error) {
                    console.error('Error updating payment state:', error);
                });
            }
        },


         downloadDocuments: function (event) {
            const $button = $(event.currentTarget);
                const documentIds = $button.data('docs');
                if (!documentIds) {
                        alert("No Document find.");
                        return;
                    }


                console.log(documentIds);
                const ids = documentIds.match(/\d+/g);

                console.log(ids);

                if (ids && ids.length > 0) {
                    ids.forEach(id => {
                        const docUrl = `/web/content/${id}?download=true`; // Adjust URL as necessary

                        const link = document.createElement('a');
                        link.href = docUrl; // Set the URL
                        link.download = `Document_${id}`; // Optional: set a default name

                        document.body.appendChild(link);
                        link.click();
                        document.body.removeChild(link);
                    });
                } else {
                    alert("No documents available for download."); // If no IDs found
                }
            }

    });

    // Initialize the widget when the document is ready
    $(document).ready(function () {
        const widget = new UpdateEngineerWidget();
        widget._start();
    });
});
