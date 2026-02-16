odoo.define('kg_sgs_application.updateEngineer', function (require) {
    "use strict";

    const Widget = require('web.Widget');
    const ajax = require('web.ajax');

    const UpdateEngineerWidget = Widget.extend({

        _start: function () {
            console.log('_start function called');

            // Bind events to elements
            $(document).on('change', '.sce-select', this._onEngineerChange.bind(this));
            $(document).on('change', '.payment-state-select', this._onPaymentStateChange.bind(this));
            $(document).on('click', '.download-docs-btn', this.downloadDocuments.bind(this));
        },

_onEngineerChange: function (event) {
    console.log('Change event triggered for sce-select');
    const $target = $(event.currentTarget);
    const selectedEngineerId = $target.val();  // Selected Engineer ID
    const applicationId = $target.data('id');  // Application ID

    if ($target.hasClass('updating')) {
        return; // Prevent if the same element is being updated already
    }

    console.log('selectedEngineerId', selectedEngineerId);
    console.log('applicationId', applicationId);

    if (selectedEngineerId && applicationId) {
        $target.addClass('updating');

        ajax.jsonRpc('/get/batch-id', 'call', {
            application_id: applicationId
        }).then(function(batchResponse) {
            if (batchResponse.success) {
                const batchId = batchResponse.batch_id;
                console.log('Current Batch ID:', batchId);

                if (batchId) {
                    ajax.jsonRpc('/get/all-applications', 'call', {})
                        .then(function(response) {
                            if (response.success) {
                                const batchDict = response.batch_dict;

                                if (batchDict[batchId]) {
                                    batchDict[batchId].forEach(function(appId) {
                                        ajax.jsonRpc('/update/engineer', 'call', {
                                            application_id: appId,
                                            engineer_id: selectedEngineerId
                                        }).then(function(updateResponse) {
                                            if (updateResponse.success) {
                                                console.log('Engineer updated for application:', appId);
                                            } else {
                                                console.error('Failed to update engineer for application', appId);
                                            }
                                        }).catch(function(error) {
                                            console.error('Error updating engineer for application', appId, error);
                                        });
                                    });
                                }
                            }
                        }).catch(function(error) {
                            console.error('Error fetching batch dictionary:', error);
                        });
                } else {
                    // If no batch ID exists, update only the current application
                    ajax.jsonRpc('/update/engineer', 'call', {
                        application_id: applicationId,
                        engineer_id: selectedEngineerId
                    }).then(function(updateResponse) {
                        if (updateResponse.success) {
                            console.log('Engineer updated for application:', applicationId);
                        } else {
                            console.error('Failed to update engineer for application', applicationId);
                        }
                    }).catch(function(error) {
                        console.error('Error updating engineer for application', applicationId, error);
                    });
                }
            }
        }).catch(function(error) {
            console.error('Error fetching batch_id:', error);
        }).finally(function() {
            $target.removeClass('updating');
        });
    }
}
,
        _onPaymentStateChange: function (event) {
            console.log('Change event triggered for payment state');

            const $target = $(event.currentTarget);
            const selectedPaymentState = $target.val();
            const applicationId = $target.data('id');

            if (selectedPaymentState && applicationId) {
                ajax.jsonRpc('/update/payment_state', 'call', {
                    application_id: applicationId,
                    payment_state: selectedPaymentState,
                }).then(function (response) {
                    if (response.success) {
                        console.log('Payment state updated successfully');
                        const $paymentStateElement = $('#payment-state-' + applicationId);
                        if ($paymentStateElement.length) {
                            $paymentStateElement.text(response.updated_payment_state); // Update the UI with the new payment state
                        }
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
                alert("No Document found.");
                return;
            }

            console.log(documentIds);
            const ids = documentIds.match(/\d+/g);
            console.log(ids);

            if (ids && ids.length > 0) {
                ids.forEach(id => {

                    const docUrl = `/web/content/${id}?download=true`;
                    console.log("docUrl",docUrl)

                    const link = document.createElement('a');
                                        console.log("link",link)

                    link.href = docUrl;
                    link.download = `Document_${id}`;
                    console.log("link",link)

                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                });
            } else {
                alert("No documents available for download.");
            }
        }

    });

    // Initialize the widget when the document is ready
    $(document).ready(function () {
        const widget = new UpdateEngineerWidget();
        widget._start();
    });
});
