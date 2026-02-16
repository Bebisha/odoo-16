odoo.define('kg_sgs_application.delete_all_products', function (require) {
    "use strict";

    var ajax = require('web.ajax');

    window.deleteAllProductRows = function(buttonElement) {
    var applicationId = buttonElement.getAttribute('data-application-id');
//     $(`#hidden_button}`).click();

    if (applicationId === 'none') {
        const tableBody = document.getElementById("data-body");
       if (tableBody) {
                const rows = tableBody.getElementsByTagName("tr");
                Array.from(rows).forEach(function(row) {
                    row.remove();
                });
                location.reload();

            }
        return;
    }


    var url = '/clear_product_ids';

    ajax.jsonRpc(url, 'call', {
        'application_id': applicationId,
    }).then(function(response) {
        if (response.status === 'success') {
            alert("All products  have been removed.");
            const tableBody = document.getElementById("data-body");
            if (tableBody) {
                tableBody.innerHTML = "";
            }
                    location.reload();

        } else {
            alert("Failed to remove products for this application.");
        }
    }).catch(function(error) {
        console.error("Error occurred:", error);
        alert("An error occurred while removing products.");
    });
};

});
