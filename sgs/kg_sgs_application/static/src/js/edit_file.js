odoo.define('kg_sgs_application.edit_product', function (require) {
    "use strict";

    var ajax = require('web.ajax');

    $(document).ready(function () {
        console.log('Document Ready');

        const editButtons = document.querySelectorAll('.edit-button-app');

        editButtons.forEach(function (button) {
            button.addEventListener('click', function () {
                const productId = button.getAttribute('data-product-id');
                const ApplicationId = button.getAttribute('data-application-id');
                openCustomPopup(productId);
                 console.log(ApplicationId,)

                 if (ApplicationId) {
                     document.querySelector('.submit-button').style.setProperty('display', 'none', 'important');

                     document.querySelector('#updateButton').style.setProperty('display', 'block', 'important');
                } else {
                    document.querySelector('.submit-button').style.display = 'block';
                }
            });
        });

        $('#updateButton').on('click', function () {
            saveProductUpdates();
        });
    });

  function openCustomPopup(productId) {
    console.log('Fetching product data for ID:', productId);

    ajax.jsonRpc('/fetch_product_data', 'call', { product_id: productId })
        .then(function (response) {
            if (response && response.success) {
                const productData = response.data;
                document.getElementById('edit_description').value = productData.description || '';
                document.getElementById('edit_brand').value = productData.brand || '';
                document.getElementById('edit_model').value = productData.model || '';
                document.getElementById('edit_report_date').value = productData.report_date || '';
                document.getElementById('edit_test_report').value = productData.test_report || '';
                document.getElementById('edit_factory').value = productData.factory || '';
                document.getElementById('edit_dimension').value = productData.dimension || '';
                document.getElementById('edit_barcode').value = productData.barcode || '';
                document.getElementById('edit_product_id').value = productId;
                console.log(productData,'productData.standard_ids')
                $('#edit_standard_ids').val(productData.standard_ids).trigger('change');





//                const standardField = document.getElementById('edit_standard');
//                console.log(standardField,"standardField")
//                if (productData.standard_id) {
//                    standardField.value = productData.standard_id;
//                }
                const countryField = document.getElementById('edit_country');
                if (productData.country_id) {
                    countryField.value = productData.country_id;
                }


                document.getElementById('editForm').style.display = 'block';
            } else {
                alert('Failed to fetch product data. Please try again.');
            }
        })
        .catch(function (error) {
            console.error('Error fetching product data:', error);
            alert('An error occurred while fetching product data.');
        });
}
    function saveProductUpdates() {
        const productId = $('#edit_product_id').val();
        if (!productId) {
            alert('Product ID is missing. Cannot update the product.');
            return;
        }
        const newStandardIds=[]
        $('#edit_standard_ids option').each(function() {
if ($(this).prop('selected')) {
        newStandardIds.push(parseInt($(this).val(), 10));
    }
//            }
        });
        console.log('newStandardIds,newStandardIds',newStandardIds);


        const updatedData = {
            product_id: productId,
            name: $('#edit_description').val(),
            brand_name: $('#edit_brand').val(),
            model_no: $('#edit_model').val(),
            test_report_date: $('#edit_report_date').val(),
            test_report: $('#edit_test_report').val(),
            standard_ids: newStandardIds,
            factory: $('#edit_factory').val(),
            dimension_size: $('#edit_dimension').val(),
            barcode: $('#edit_barcode').val(),
            country_id: parseInt($('#edit_country').val(), 10),
        };

        console.log('Updated Data:', updatedData);

        ajax.jsonRpc('/update_product_data', 'call', updatedData)
            .then(function (response) {
                if (response && response.success) {
                    alert('Product updated successfully!');
                    closeCustomPopup();
                    location.reload();
                } else {
                    alert(response.error || 'Failed to update product. Please try again.');
                }
            })
            .catch(function (error) {
                console.error('Error updating product:', error);
                alert('An error occurred while updating the product.');
            });
    }

   function closeCustomPopup() {
    document.getElementById('editForm').style.display = 'none';
    }

    $('#editForm #cancelButton').off('click').on('click', function () {
        closeCustomPopup();
    });



    window.closeCustomPopup = closeCustomPopup;
});
