odoo.define('kg_sgs_application.unlink_product', function (require) {
    "use strict";

    var ajax = require('web.ajax');

    window.unlinkProduct = function(buttonElement) {
        var applicationId = buttonElement.getAttribute('data-application-id');
        var productId = buttonElement.getAttribute('data-product-id');

        if (confirm("Are you sure you want to delete this product?")) {
            ajax.jsonRpc('/unlink_product', 'call', {
                application_id: applicationId,
                product_id: productId
            }).then(function (response) {
                if (response.status === 'success') {
                    buttonElement.closest('tr').remove();
                    location.reload()
                } else {
                    alert("An error occurred while deleting the product.");
                }
            }).catch(function (error) {
                console.error("AJAX error:", error);
                alert("Failed to delete product.");
            });
        }
    };
});
