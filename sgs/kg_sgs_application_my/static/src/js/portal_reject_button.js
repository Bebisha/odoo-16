odoo.define('your_module_name.reject_application', function (require) {
    'use strict';

    var rpc = require('web.rpc');
    var Dialog = require('web.Dialog');

    function createDialog(application_id, action, state) {
        var dialog = new Dialog(this, {
            title: action === 'reject' ? "Are you sure you want to reject?" : "Are you sure you want to approve?",
            $content: $('<div>', {
                html: '<p>' + (action === 'reject' ?
                    "Please enter the reason for rejecting the application:" :
                    "Please enter the reason for approving the application:") + '</p>' +
                    '<textarea id="action_reason" class="form-control" rows="4" style="width:600px;"></textarea>'
            }),
            buttons: [
                {
                    text: "Yes",
                    classes: "btn-primary",
                    click: function() {
                        var reason = $('#action_reason').val().trim();

                        if (action === 'reject' && !reason) {
                            Dialog.alert(this, "Please enter a reason.", {
                                title: "Warning"
                            });
                            return;
                        }

                        console.log('Fetching batch_id, engineer_id, and product_ids for application_id:', application_id);
                        rpc.query({
                            model: 'sgs.application',
                            method: 'search_read',
                            args: [[['id', '=', application_id]], ['batch_id', 'engineer_id', 'product_ids','senior_engineer_id','document_ids']],
                        }).then(function(application) {
                            console.log('Application data fetched:', application);
                            if (application.length > 0) {
                                var applicationData = application[0];
                                console.log('applicationData',applicationData)
                                var batch_id = applicationData.batch_id;
                                var engineer_id = applicationData.engineer_id;
                                var document_ids = applicationData.document_ids;
                                var senior_engineer_id = applicationData.senior_engineer_id;
                                var product_ids = applicationData.product_ids;

                                if (!engineer_id) {
                                    Dialog.alert(this, "This application is missing an assigned engineer.", {
                                        title: "Error"
                                    });
                                    return;
                                }
                                if (!senior_engineer_id) {
                                    Dialog.alert(this, "This application is missing a Senior Conformity engineer.", {
                                        title: "Error"
                                    });
                                    return;
                                }
                                if (!document_ids || !document_ids.length) {
                                    Dialog.alert(this, "This application is missing Checklist.", {
                                        title: "Error"
                                    });
                                    return;
                                }


                                if (product_ids && product_ids.length > 0) {
                                    console.log('Fetching product lines for validation');
                                    rpc.query({
                                        model: 'sgs.product',
                                        method: 'search_read',
                                        args: [[['id', 'in', product_ids]], ['name', 'brand_name', 'standard_ids', 'model_no', 'dimension_size']],
                                    }).then(function(products) {
                                        console.log('Product lines fetched:', products);

                                        var invalidProducts = products.filter(function(product) {
                                            return !product.name || !product.brand_name || !product.standard_ids || !product.model_no || !product.dimension_size;
                                        });

                                        if (invalidProducts.length > 0) {
                                            Dialog.alert(this, "Some product lines have missing data. Please review them.", {
                                                title: "Error"
                                            });
                                            return;
                                        }

                                        console.log('All product lines are valid. Proceeding with the operation.');
                                        updateApplications( application_id, reason, state, dialog);
                                        sendApplicationMail(application_id, state, reason);

                                    }).catch(function (error) {
                                        console.error('Error fetching product lines:', error);
                                    });
                                } else {
                                    console.log('No product_ids to validate. Proceeding with the operation.');
                                    updateApplications( application_id, reason, state, dialog);
                                    sendApplicationMail(application_id, state, reason);

                                }
                            } else {
                                console.error('Application not found or missing data.');
                            }
                        }).catch(function (error) {
                            console.error('Error fetching application data:', error);
                        });
                    }
                },
                {
                    text: "No",
                    click: function() {
                        dialog.close();
                    }
                }
            ]
        });
        return dialog;
    }







   function updateApplications(application_id, reason, state, dialog) {
    const formatted_time = new Date().toISOString().slice(0, 19).replace('T', ' ');

    function addTimelineEvent(application_id) {
        console.log('timeline clicked', application_id);
        rpc.query({
            model: 'sgs.application',
            method: 'add_timeline_event',
            args: [application_id],
        }).catch(function(error) {
            console.error('Failed to add timeline event:', error);
        });
    }

    // Only handle the single application
    rpc.query({
        model: 'sgs.application',
        method: 'write',
        args: [[application_id], {
            'state': state,
            'remarks': reason
        }],
    }).then(function(result) {
        if (result) {
            $(`tr[data-id="${application_id}"] td:nth-child(5)`).text(state === 'rejected' ? 'Rejected' : 'Approved');
            addTimelineEvent(application_id);
            dialog.close();
            location.reload();
        } else {
            alert('Failed to update the application.');
        }
    }).catch(function(error) {
        console.error('Failed to update the application:', error);
    });
}
   function sendApplicationMail(application_id, state, reason) {
    rpc.query({
        route: '/application/send_mail',
        params: {
            application_id: application_id,
            state: state,
            reason: reason || ''
        }
    }).then(function (result) {
        if (result.status === 'success') {
            console.log(result.message);
        } else {
            console.error(result.message);
        }
    }).catch(function (error) {
        console.error('Error sending mail:', error);
    });
}



    $(document).on('click', '.reject-btn', function (ev) {
        ev.preventDefault();
        var application_id = $(this).data('id');
        console.log('Reject button clicked, application_id:', application_id);

        var dialog = createDialog(application_id, 'reject', 'rejected');
        dialog.open();
    });

    $(document).on('click', '.approve-btn', function (ev) {
        ev.preventDefault();
        var application_id = $(this).data('id');
        console.log('Approve button clicked, application_id:', application_id);

        var dialog = createDialog(application_id, 'approve', 'sent_sce');
        dialog.open();
    });
});