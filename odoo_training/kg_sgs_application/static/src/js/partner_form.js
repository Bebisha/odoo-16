odoo.define('kg_sgs_application.partner_creation', function (require) {
    "use strict";

    var ajax = require('web.ajax');


    $(document).ready(function () {
        $('#partnerForm').on('submit', function (e) {
            e.preventDefault();

            const name = $('#name').val();
            const phone = $('#phone').val();
            const email = $('#email').val();

            ajax.jsonRpc('/booking/create_partner', 'call', {
                name: name,
                phone: phone,
                email: email
            }).then(function (response) {
                if (response.success) {
                    closeForm();
                    let partnerSelect = $('#partner');
                    let newOption = new Option(response.partner.name, response.partner.id, true, true);
                    partnerSelect.append(newOption);
                    partnerSelect.val(response.partner.id);
                } else {
                    alert('Error creating partner: ' + response.error);
                }
            }).catch(function () {
                alert('Failed to create partner');
            });
        });
    });
});