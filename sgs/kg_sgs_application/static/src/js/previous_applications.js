odoo.define('kg_sgs_application.product_application_check', function(require) {
    "use strict";

    var publicWidget = require('web.public.widget');
    var ajax = require('web.ajax'); // Ensure ajax is included

    publicWidget.registry.ProductApplicationCheck = publicWidget.Widget.extend({
        selector: '#tableproduct',

        start: function() {
            // Click event for hidden button
            $(document).on('click', '.hidden-button', this._onHiddenButtonClick.bind(this));
        },

        _onHiddenButtonClick: function(event) {
            const brandModelPairs = [];
            $('#tableproduct tbody tr').each(function() {
                const brand = $(this).find(`input[name^='brand_name']`).val();
                const modelNo = $(this).find(`input[name^='model_no']`).val();

                if (brand && modelNo) {
                    brandModelPairs.push([brand, modelNo]);
                }
            });

            // AJAX call using jsonRpc
            ajax.jsonRpc('/get_applications', 'call', {
                brand_model_pairs: brandModelPairs
            }).then(function(response) {
                const $stylishTableBody = $('.stylish-table tbody');
                $stylishTableBody.empty();

                if (response.applications && response.applications.length) {
                    response.applications.forEach(app => {
                        const appRow = `
                            <tr class="hover-row">
                                <td style="padding: 12px 20px; text-align: left;">${app.name}</td>
                                <td style="padding: 12px 20px; text-align: left;">${app.certificate_no}</td>
                                <td style="padding: 12px 20px; text-align: left;">${app.engineer_name}</td>
                            </tr>
                        `;
                        $stylishTableBody.append(appRow);
                    });
                } else {
                    const noDataRow = `
                        <tr>
                            <td colspan="3" style="text-align: center; padding: 12px;">No applications found for the provided brands and models.</td>
                        </tr>
                    `;
                    $stylishTableBody.append(noDataRow);
                }
            }).catch(function(error) {
                console.error('Error fetching applications:', error);
            });
        }
    });

    return publicWidget.registry.ProductApplicationCheck; // <- Make sure this stays inside the define function and not outside
});
