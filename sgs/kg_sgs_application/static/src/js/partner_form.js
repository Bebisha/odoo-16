odoo.define('kg_sgs_application.partner_creation', function (require) {
    "use strict";

    var ajax = require('web.ajax');
    var rpc = require('web.rpc');

    $(document).ready(function () {
        $('#partnerForm').on('submit', function (e) {
            e.preventDefault();

            const name = $('#name').val();
            const phone = $('#phone').val();
            const email = $('#email').val();
            const tradelicence_validity = $('#tradelicence_validity').val();
            const tradelicence_no = $('#tradelicence_no').val();

            const childRecords = [];
            $('#childRecordsTable tr').each(function () {
                const childName = $(this).find('input[name="child_name[]"]').val();
                const childPhone = $(this).find('input[name="child_phone[]"]').val();
                const childEmail = $(this).find('input[name="child_email[]"]').val();

                if (childName || childPhone || childEmail) {
                    childRecords.push({
                        name: childName,
                        phone: childPhone,
                        email: childEmail
                    });
                }
            });

            const dataToSend = {
                name: name,
                phone: phone,
                email: email,
                tradelicence_validity: tradelicence_validity,
                tradelicence_no: tradelicence_no,
                child_records: childRecords
            };

            ajax.jsonRpc('/booking/create_partner', 'call', dataToSend).then(function (response) {
                if (response.success) {
                    closeForm();

                    let partnerSelect = $('#partner');
                    let newOption = new Option(response.partner.name, response.partner.id, true, true);
                    partnerSelect.append(newOption);
                    partnerSelect.val(response.partner.id);

                    const partnerId = response.partner.id;
                    rpc.query({
                        model: 'sgs.application',
                        method: 'get_attention',
                        args: [partnerId],
                    }).then(function (attentions) {
                        const attentionDropdown = $('#attention');
                        attentionDropdown.empty();
                                    const selectedValues = [];


//                        attentions.forEach(function (attention) {
//                            var option = document.createElement("option");
//                            option.value = attention.id;
//                            option.text = attention.name;
//                            attentionDropdown.append(option);
//                        });
 attentions.forEach(function (attention) {
                const opt = document.createElement("option");
                            opt.value = attention.id;
                opt.text = attention.name;

console.log('attentions',attention)

                // ✅ Mark as selected by default
                opt.setAttribute('selected', 'selected');
                opt.selected = true;

                attentionDropdown.append(opt);
                selectedValues.push(opt.value);
            });
             const selectedList = selectedValues.join(',');
            console.log("Preselected Attention IDs:", selectedList);

            $('#attention').trigger('change');  // Sync with select2 or form listeners
                    }).catch(function (error) {
                        console.error("Failed to fetch attentions:", error);
                    });

                } else {
                   console.error('error')
                }
            }).catch(function () {
                alert('Failed to create partner');
            });
        });
    });
});
