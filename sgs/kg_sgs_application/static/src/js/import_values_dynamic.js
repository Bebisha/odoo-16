odoo.define('kg_sgs_application.sgs_application_import', function(require){
    'use strict';
    var core = require('web.core');
    var rpc = require('web.rpc');
    var session = require('web.session');
    var ajax = require('web.ajax');
    var _t = core._t;
//    var ClientErrorDialog = require('web.ClientErrorDialog');




$(document).ready(function() {

    function populateAttentionDropdownImport() {
        var partner = document.getElementById("partner_import");
        var attentionDropdown = document.getElementById("attention_import");
        var warningMessage = document.getElementById("warningMessage"); // Assuming a div or element with this id for the warning

        if (!partner || !attentionDropdown) {
            return;
        }

        var partnerValue = partner.value;

        attentionDropdown.innerHTML = '';

        // Clear any previous warnings
        if (warningMessage) {
            warningMessage.style.display = 'none'; // Hide the warning message initially
        }

        // Populate attention dropdown with a placeholder option
        var placeholderOption = document.createElement("option");
        placeholderOption.value = '';
        placeholderOption.text = '';
        attentionDropdown.appendChild(placeholderOption);

        if (partnerValue) {
            rpc.query({
                model: 'sgs.application',
                method: 'get_attention',
                args: [partnerValue],
            }).then(function(attentions) {
                attentions.forEach(function(attention) {
                    var option = document.createElement("option");
                    option.value = attention.id;
                    option.text = attention.name;
                    attentionDropdown.appendChild(option);
                });
            }).catch(function(error) {
                console.error("Failed to fetch attentions:", error);
            });



            var partnerId = parseInt(partnerValue, 10); // Ensure partnerValue is an integer

            rpc.query({
                model: 'res.partner',
                method: 'search_read',
                args: [[['id', '=', partnerId]], ['trade_validity']],
            }).then(function(partnerData) {

                if (partnerData && partnerData.length > 0) {
                    var tradeValidity = partnerData[0].trade_validity;

                    if (tradeValidity) {
                        var currentDate = new Date();
                        var validityDate = new Date(tradeValidity);

                        if (validityDate < currentDate) {
                            if (warningMessage) {

                                warningMessage.style.display = 'block';
                                warningMessage.textContent = "Warning: The Company's trade validity has expired.";
                            }
                        } else {
                            if (warningMessage) {
                                warningMessage.style.display = 'none';
                            }
                        }
                    }
                }
            }).catch(function(error) {
                console.error("RPC Call Error - Company's Trade Validity:", error);
            });


        }
    }

    if (document.getElementById("partner_import") && document.getElementById("attention_import")) {
        populateAttentionDropdownImport();
    } else {
        console.warn("Partner or attention elements are not found yet. Waiting for DOM updates...");
        $(document).on('DOMSubtreeModified', function() {
            if (document.getElementById("partner_import") && document.getElementById("attention_import")) {
                populateAttentionDropdownImport();
                $(document).off('DOMSubtreeModified'); // Remove the event listener after the first call
            }
        });
    }

    $(document).on("change", "#partner_import", function() {
        $("#attention_import").empty().trigger('change');
        populateAttentionDropdownImport();
    });





function populateProductCategoryDropdown_import() {

    var regulation = document.getElementById("regulation_import");
    var prodCatDropdown = document.getElementById("pro_cate_import");

    if (!regulation || !prodCatDropdown) {
        console.error("Error: 'regulation_import' or 'pro_cate_import' dropdown element not found.");
        return;
    }

    prodCatDropdown.innerHTML = '';

    rpc.query({
        model: 'sgs.application',
        method: 'get_product_category_and_regulation',
        args: [regulation.value, null],
    }).then(function(response) {

        // Create a default option if there are categories or no categories
        var defaultOption = document.createElement("option");
        defaultOption.value = '';
        defaultOption.text = 'Select Product Category';
        prodCatDropdown.appendChild(defaultOption);

        // Populate the dropdown with categories if available
        if (response.categories && response.categories.length > 0) {
            response.categories.forEach(function(category) {
                var option = document.createElement("option");
                option.value = category.id;
                option.text = category.name;
                prodCatDropdown.appendChild(option);
            });
        } else {
            defaultOption.text = 'No Product Categories Available';
        }
    }).catch(function(error) {
        console.error("Error fetching product categories:", error);
    });
}


        function autoFillRegulationFieldImport() {
            var prodCatId = document.getElementById("pro_cate_import").value; // Selected Product Category ID
            console.log(prodCatId,'current product_cat')
            var regulationDropdown = document.getElementById("regulation_import"); // Regulation dropdown

            if (!prodCatId || !regulationDropdown) {
                console.error("Either Product Category or Regulation dropdown is not available.");
                return;
            }
            rpc.query({
                model: 'sgs.application',
                method: 'get_product_category_and_regulation',
                args: [null, prodCatId],
            }).then(function(response) {
            console.log(response,'response')
                if (response.regulation) {
                    regulationDropdown.value = response.regulation[0].id;
                    updateSectionFieldImport();
                    if ( regulationDropdown.value === response.regulation[0].id.toString()) {
                        console.log(`Successfully set product category to: ${response.regulation[0].name}`);
                    } else {
                        console.warn("Product category ID not found in dropdown options.");
                    }

                    console.log( response.regulation[0].id,'regulationDropdown.value')
                } else {
                    console.warn("No regulation found for the selected Product Category.");
                    regulationDropdown.value = '';
                }
            }).catch(function(error) {
                console.error("Error auto-filling regulation field:", error);
            });
        }


 function populateRegulationDropdownImport() {
    var section = document.getElementById("section_import").value;
    console.log('section:', section);
    var RegulationDropDown = document.getElementById("regulation_import");

    // Check if the required elements exist
    if (!RegulationDropDown) {
        console.error("Error: 'regulation' dropdown element not found.");
        return;
    }

    RegulationDropDown.innerHTML = '';

    // Add a placeholder option for "Select Regulation"
    var placeholderOption = document.createElement("option");
    placeholderOption.value = '';
    placeholderOption.text = 'Select Regulation';
    RegulationDropDown.appendChild(placeholderOption);

    // If section is provided, fetch regulations for that section
    if (section) {
        rpc.query({
            model: 'sgs.application',
            method: 'get_regulation',
            args: [section],
        }).then(function(regulations) {
            console.log("Received Regulations for section:", regulations);

            regulations.forEach(function(regulation) {
                var option = document.createElement("option");
                option.value = regulation.id;
                option.text = regulation.name;
                RegulationDropDown.appendChild(option);
            });
        }).catch(function(error) {
            console.error("Error fetching regulations for section:", error);
        });
    } else {
        // If no section is provided, fetch all regulations
        rpc.query({
            model: 'sgs.application',
            method: 'get_regulation',
            args: [],
        }).then(function(regulations) {
            console.log("Received All Regulations:", regulations);

            regulations.forEach(function(regulation) {
                var option = document.createElement("option");
                option.value = regulation.id;
                option.text = regulation.name;
                RegulationDropDown.appendChild(option);
            });
        }).catch(function(error) {
            console.error("Error fetching all regulations:", error);
        });
    }
}


function populateSubCategoryDropdownImport() {
    var prodCat = document.getElementById("pro_cate_import").value;
    var subCatDropdown = document.getElementById("sub_cate_import");

    if (!subCatDropdown) {
        console.error("Error: 'sub_cate' dropdown element not found.");
        return;
    }

    subCatDropdown.innerHTML = '';

    var placeholderOption = document.createElement("option");
    placeholderOption.value = '';
    placeholderOption.text = 'Select Sub Category';
    subCatDropdown.appendChild(placeholderOption);

    rpc.query({
        model: 'sgs.application',
        method: 'get_sub_categories_and_product_category',
        args: [prodCat ? prodCat : null], // Use prodCat if available, otherwise null
    }).then(function(response) {
        console.log("Received Data:", response);

        response.sub_categories.forEach(function(category) {
            var option = document.createElement("option");
            option.value = category.id;
            option.text = category.name;
            subCatDropdown.appendChild(option);
        });
    }).catch(function(error) {
        console.error("Error fetching sub-categories:", error);
    });
}



function updateProductCategoryFieldImport() {
    var subCategoryId = document.getElementById("sub_cate_import").value;

    if (subCategoryId) {
        rpc.query({
            model: 'sgs.application',
            method: 'get_sub_categories_and_product_category',
            args: [null, subCategoryId],
        }).then(function(response) {
            console.log("Product Category Retrieved:", response.product_category);

            var prodCatDropdown = document.getElementById("pro_cate_import");
            console.log(prodCatDropdown,'prodCatDropdown')

            if (prodCatDropdown) {
                var productCategory = response.product_category[0];

                if (productCategory) {
                    prodCatDropdown.value = productCategory.id;
                    autoFillRegulationFieldImport();

                    if (prodCatDropdown.value === productCategory.id.toString()) {
                        console.log(`Successfully set product category to: ${productCategory.name}`);
                    } else {
                        console.warn("Product category ID not found in dropdown options.");
                    }
                } else {
                    console.warn("No product category found in the response.");
                    prodCatDropdown.value = '';
                }
            }
        }).catch(function(error) {
            console.error("Error fetching product category:", error);
        });
    }
}

function updateSectionFieldImport() {
    var regulationId = document.getElementById("regulation_import").value;
    var sectionDropdown = document.getElementById("section_import");

    if (!sectionDropdown) {
        console.error("Section dropdown element not found.");
        return;
    }

    sectionDropdown.innerHTML = ''; // Clear existing options

    if (regulationId) {
        rpc.query({
            model: 'sgs.application',
            method: 'get_all_sections',  // Fetch all sections
            args: [],
        }).then(function(allSections) {
            console.log("All Sections Retrieved:", allSections);

            if (allSections && allSections.data) {
                allSections = allSections.data;
            }

            if (Array.isArray(allSections)) {
                allSections.forEach(function(section) {
                    var option = document.createElement("option");
                    option.value = section.id;
                    option.text = section.name;
                    sectionDropdown.appendChild(option);
                    console.log("Section option added:", option);
                });
            } else {
                console.error("Error: The response is not an array", allSections);
            }

            rpc.query({
                model: 'sgs.application',
                method: 'get_sections_by_regulation',
                args: [regulationId],
            }).then(function(response) {
                console.log("Sections Retrieved for Regulation:", response);

                if (Array.isArray(response)) {
                    response.forEach(function(section) {
                        var options = sectionDropdown.querySelectorAll('option');
                        options.forEach(function(option) {
                            if (option.value == section.id) {
                                option.selected = true;
                            }
                        });
                    });
                } else {
                    console.error("Error: The response is not an array", response);
                }
            }).catch(function(error) {
                console.error("Error fetching sections by regulation:", error);
            });

        }).catch(function(error) {
            console.error("Error fetching all sections:", error);
        });

    } else {
        console.warn("No regulation selected.");
        sectionDropdown.innerHTML = '<option value="">Select a regulation first</option>';
    }
}


    $(document).on("change", "#section_import", function() {
        console.log("Section dropdown changed");
        populateRegulationDropdownImport();
    });

    $(document).on("change", "#regulation_import", function() {
    console.log("Regulation dropdown changed");
    populateProductCategoryDropdown_import();
});

$(document).on("change", "#regulation_import", function() {
    console.log("Regulation dropdown changed");
    updateSectionFieldImport();
});





    $(document).on("change", "#pro_cate_import", function() {
        console.log("Product Category dropdown changed");
        populateSubCategoryDropdownImport();
        autoFillRegulationFieldImport();
    });

    $(document).on("change", "#sub_cate_import", function() {
        console.log("Sub Category dropdown changed");
        updateProductCategoryFieldImport();




    });

    if ($("#section_import").length && $("#pro_cate_import").length && $("#sub_cate_import").length) {
        console.log("Populating dropdowns on initial load");
//        populateProductCategoryDropdown_import();
        populateRegulationDropdownImport();
        populateSubCategoryDropdownImport();
    } else {
        console.warn("Dropdown elements not found during initial load.");
    }
    });

});