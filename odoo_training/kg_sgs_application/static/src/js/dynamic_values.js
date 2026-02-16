odoo.define('kg_sgs_application.sgs_application', function(require){
    'use strict';
    var core = require('web.core');
    var rpc = require('web.rpc');
    var session = require('web.session');
    var ajax = require('web.ajax');
    var _t = core._t;




$(document).ready(function() {
    console.log("Document is ready");

    function populateAttentionDropdown() {
        var partner = document.getElementById("partner");
        var attentionDropdown = document.getElementById("attention");

        if (!partner || !attentionDropdown) {
            return;
        }

        var partnerValue = partner.value;

        attentionDropdown.innerHTML = '';

        // Populate attention dropdown with a placeholder option
        var placeholderOption = document.createElement("option");
        placeholderOption.value = '';
        placeholderOption.text = '';
        attentionDropdown.appendChild(placeholderOption);

        if (partnerValue) {
            // Make RPC call to get attentions
            rpc.query({
                model: 'sgs.application',
                method: 'get_attention',
                args: [partnerValue],
            }).then(function(attentions) {

                // Populate attention dropdown with fetched attentions
                attentions.forEach(function(attention) {
                    var option = document.createElement("option");
                    option.value = attention.id;
                    option.text = attention.name;
                    attentionDropdown.appendChild(option);
                });
            }).catch(function(error) {
                console.error("Failed to fetch attentions:", error);
            });
        }
    }

    // Call the function to populate dropdown when the document is ready
    if (document.getElementById("partner") && document.getElementById("attention")) {
        populateAttentionDropdown();
    } else {
        console.warn("Partner or attention elements are not found yet. Waiting for DOM updates...");
        $(document).on('DOMSubtreeModified', function() {
            if (document.getElementById("partner") && document.getElementById("attention")) {
                populateAttentionDropdown();
                $(document).off('DOMSubtreeModified'); // Remove the event listener after the first call
            }
        });
    }

    // Trigger attention dropdown population when the partner dropdown changes
    $(document).on("change", "#partner", function() {
        console.log("Partner dropdown changed");
        populateAttentionDropdown();
    });



        console.log("Document is ready");

    function populateProductCategoryDropdown() {
    var section = document.getElementById("section").value;
    var productCatDropdown = document.getElementById("pro_cate");
    var applicationValue = document.getElementById("application_id").value;

    // Check if the required elements exist
    if (!productCatDropdown) {
        console.error("Error: 'pro_cate' dropdown element not found.");
        return;
    }

    if (applicationValue) {
        // Directly set the value of the dropdown to application.product_category_id
        var applicationCategoryId = document.getElementById("application_category_id").value;
        var applicationCategoryName = document.getElementById("application_category_name").value;
        console.log(applicationCategoryId, 'Category ID retrieved from application_category_id');

        // Clear existing options and add a placeholder
        productCatDropdown.innerHTML = ''; // Clear any existing options

        // Optional: Add a placeholder option if needed
//        var placeholderOption = document.createElement("option");
//        placeholderOption.value = '';
//        placeholderOption.text = 'Select Product Category';
//        productCatDropdown.appendChild(placeholderOption);

        if (applicationCategoryId) {
            // Create an option to match the applicationCategoryId
            var matchingOption = document.createElement("option");
            matchingOption.value = applicationCategoryId;
            matchingOption.text = applicationCategoryName; // Adjust the text as needed
            productCatDropdown.appendChild(matchingOption);

            // Set the dropdown's value to the applicationCategoryId
            productCatDropdown.value = applicationCategoryId;
            console.log("Dropdown value set to:", productCatDropdown.value);
        }

        // Optionally hide or disable the dropdown if not needed
        // productCatDropdown.style.display = 'none'; // Hide the dropdown
        // productCatDropdown.disabled = true; // Disable the dropdown if needed
    } else {
        // Proceed with normal dropdown population if applicationValue is not present
        productCatDropdown.innerHTML = '';

        // Add a placeholder option
        var placeholderOption = document.createElement("option");
        placeholderOption.value = '';
        placeholderOption.text = 'Select Product Category';
        productCatDropdown.appendChild(placeholderOption);

        if (section) {
            // Make RPC call to get product categories
            rpc.query({
                model: 'sgs.application',
                method: 'get_product_category',
                args: [section],
            }).then(function(prod_cat) {
                console.log("Received Product Categories:", prod_cat);

                // Populate Product Category dropdown with fetched categories
                prod_cat.forEach(function(category) {
                    var option = document.createElement("option");
                    option.value = category.id;
                    option.text = category.name;
                    productCatDropdown.appendChild(option);
                });
            }).catch(function(error) {
                console.error("Error fetching product categories:", error);
            });
        }
    }
}


function populateSubCategoryDropdown() {
    var prodCat = document.getElementById("pro_cate").value;
    var subCatDropdown = document.getElementById("sub_cate");
    var applicationValue = document.getElementById("application_id").value;

    // Check if the required elements exist
    if (!subCatDropdown) {
        console.error("Error: 'sub_cate' dropdown element not found.");
        return;
    }

    if (applicationValue) {
        // Directly set the value of the dropdown to application.sub_category_id
        var applicationSubCategoryId = document.getElementById("app_sub_category_id").value;
        var applicationSubCategoryName = document.getElementById("app_sub_category_name").value;
        console.log(applicationSubCategoryId, 'Sub Category ID retrieved from application_sub_category_id');

        // Clear existing options and add a placeholder
        subCatDropdown.innerHTML = ''; // Clear any existing options

        if (applicationSubCategoryId) {
            // Create an option to match the applicationSubCategoryId
            var matchingOption = document.createElement("option");
            matchingOption.value = applicationSubCategoryId;
            matchingOption.text = applicationSubCategoryName; // Adjust the text as needed
            subCatDropdown.appendChild(matchingOption);

            // Set the dropdown's value to the applicationSubCategoryId
            subCatDropdown.value = applicationSubCategoryId;
            console.log("Dropdown value set to:", subCatDropdown.value);
        }

        // Optionally hide or disable the dropdown if not needed
        // subCatDropdown.style.display = 'none'; // Hide the dropdown
        // subCatDropdown.disabled = true; // Disable the dropdown if needed
    } else {
        // Proceed with normal dropdown population if applicationValue is not present
        subCatDropdown.innerHTML = '';

        // Add a placeholder option
        var placeholderOption = document.createElement("option");
        placeholderOption.value = '';
        placeholderOption.text = 'Select Sub Category';
        subCatDropdown.appendChild(placeholderOption);

        if (prodCat) {
            // Make RPC call to get sub-categories
            rpc.query({
                model: 'sgs.application',
                method: 'get_sub_category',
                args: [prodCat],
            }).then(function(sub_cat) {
                console.log("Received Sub Categories:", sub_cat);

                // Populate Sub Category dropdown with fetched sub-categories
                sub_cat.forEach(function(category) {
                    var option = document.createElement("option");
                    option.value = category.id;
                    option.text = category.name;
                    subCatDropdown.appendChild(option);
                });
            }).catch(function(error) {
                console.error("Error fetching sub-categories:", error);
            });
        }
    }
}


    // Trigger dropdown population when the respective dropdowns change
    $(document).on("change", "#section", function() {
        console.log("Section dropdown changed");
        populateProductCategoryDropdown();
    });

    $(document).on("change", "#pro_cate", function() {
        console.log("Product Category dropdown changed");
        populateSubCategoryDropdown();
    });

    // Optional: Trigger initial population if needed
    if ($("#section").length && $("#pro_cate").length && $("#sub_cate").length) {
        console.log("Populating dropdowns on initial load");
        populateProductCategoryDropdown();
        populateSubCategoryDropdown();
    } else {
        console.warn("Dropdown elements not found during initial load.");
    }




});

});