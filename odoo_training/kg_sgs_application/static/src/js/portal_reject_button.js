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

                        console.log(state, 'State before performing action');


                        rpc.query({
                            model: 'sgs.application',
                            method: 'write',
                            args: [[application_id],{
                            'state': state,
                            'remarks': reason
                            }],
                        }).then(function (result) {
                            if (result) {

                                $(`tr[data-id="${application_id}"] td:nth-child(5)`).text(state === 'rejected' ? 'Rejected' : 'Approved');
                                dialog.close();

                                location.reload();
                            } else {
                                alert('Failed to update the application.');
                            }
                        }).catch(function (error) {
                            console.error('Failed to update the application:', error);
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
