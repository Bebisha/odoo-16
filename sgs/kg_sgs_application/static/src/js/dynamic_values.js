odoo.define('kg_sgs_application.sgs_application', function(require){
    'use strict';
    var core = require('web.core');
    var rpc = require('web.rpc');
    var session = require('web.session');
    var ajax = require('web.ajax');
    var _t = core._t;


$(document).ready(function() {

function populateAttentionDropdown() {
    const partner = document.getElementById("partner");
    const attentionDropdown = document.getElementById("attention");
    const application =  document.getElementById("application_id");

    if (!partner || !attentionDropdown) return;

    const partnerValue = partner.value;
    attentionDropdown.innerHTML = '';

    // Placeholder (optional)
    const placeholder = document.createElement("option");
    placeholder.value = '';
    placeholder.textContent = '';
    attentionDropdown.appendChild(placeholder);

    if (partnerValue) {
        rpc.query({
            model: 'sgs.application',
            method: 'get_attention',
            args: [partnerValue],
        }).then(function (attentions) {
            const selectedValues = [];

            attentions.forEach(function (attention) {
                const opt = document.createElement("option");
                opt.value = String(attention.id);
                opt.text = attention.name;

                // ✅ Mark as selected by default
                opt.setAttribute('selected', 'selected');
                opt.selected = true;

                attentionDropdown.appendChild(opt);
                selectedValues.push(opt.value);
            });

            const selectedList = selectedValues.join(',');

            $('#attention').trigger('change');  // Sync with select2 or form listeners
        }).catch(function (error) {
            console.error("Failed to fetch attentions:", error);
        });
    }
}

function populateApplicationAttentionDropdown() {
    const partner = document.getElementById("partner");
    const attentionDropdown = document.getElementById("attention");
    const application =  document.getElementById("applications");
    const applicationId = application?.value;
    if (!partner || !attentionDropdown) return;

    const partnerValue = partner.value;
    attentionDropdown.innerHTML = '';

    // Placeholder (optional)
    const placeholder = document.createElement("option");
    placeholder.value = '';
    placeholder.textContent = '';
    attentionDropdown.appendChild(placeholder);

    if (partnerValue) {
        rpc.query({
            model: 'sgs.application',
            method: 'get_attention',
            args: [partnerValue],
        }).then(function (attentions) {
            const selectedValues = [];
             if (applicationId) {
                // Fetch attentions linked to application first
                rpc.query({
                    model: 'sgs.application',
                    method: 'get_selected_attention_ids',
                    args: [applicationId],
                }).then(function (preselectedIds) {

                    attentions.forEach(function (attention) {
                        const opt = document.createElement("option");
                        opt.value = String(attention.id);
                        opt.text = attention.name;

                        if (preselectedIds.includes(attention.id)) {
                            opt.setAttribute('selected', 'selected');
                            opt.selected = true;
                        }

                        attentionDropdown.appendChild(opt);
                    });

                    $('#attention').trigger('change');
                }).catch(function (error) {
                    console.error("Failed to fetch selected attention IDs:", error);
                });
            } else {

                // No application_id selected, so just show all attentions
                attentions.forEach(function (attention) {
                    const opt = document.createElement("option");
                    opt.value = String(attention.id);
                    opt.text = attention.name;
                    attentionDropdown.appendChild(opt);
                });

                $('#attention').trigger('change');

            }
        }).catch(function (error) {
            console.error("Failed to fetch attentions:", error);
        });
    }
}




    if (document.getElementById("partner") && document.getElementById("attention")) {
        populateApplicationAttentionDropdown();
    } else {
        console.warn("Partner or attention elements are not found yet. Waiting for DOM updates...");
        $(document).on('DOMSubtreeModified', function() {
            if (document.getElementById("partner") && document.getElementById("attention")) {
                populateAttentionDropdown();
                $(document).off('DOMSubtreeModified'); // Remove the event listener after the first call
            }
        });
    }

    $(document).on("change", "#partner", function() {
        $("#attention").empty().trigger('change');
        populateAttentionDropdown();
    });


function populateRegulationDropdown() {
    var section = document.getElementById("section").value;
    var RegulationDropDown = document.getElementById("regulation");
    var applicationValue = document.getElementById("application_id").value;

    if (!RegulationDropDown) {
        console.error("Error: 'regulation' dropdown element not found.");
        return Promise.reject("Regulation dropdown not found");
    }

    RegulationDropDown.innerHTML = '';

    var fetchRegulationsPromise;
    if (section) {
        fetchRegulationsPromise = rpc.query({
            model: 'sgs.application',
            method: 'get_regulation',
            args: [section],
        });
    } else {
        fetchRegulationsPromise = rpc.query({
            model: 'sgs.application',
            method: 'get_regulation',
            args: [],
        });
    }

    return fetchRegulationsPromise.then(function (regulations) {
        var placeholderOption = document.createElement("option");
        placeholderOption.value = '';
        placeholderOption.text = 'Select Regulation';
        RegulationDropDown.appendChild(placeholderOption);

        regulations.forEach(function (regulation) {
            var option = document.createElement("option");
            option.value = regulation.id;
            option.text = regulation.name;
            RegulationDropDown.appendChild(option);
        });

        if (applicationValue) {
            var applicationRegulationId = document.getElementById("app_regulation_id").value;

            if (applicationRegulationId) {
                RegulationDropDown.value = applicationRegulationId;
            }
        }
    }).catch(function (error) {
        console.error("Error fetching regulations:", error);
    });
}


function populateProductCategoryDropdown() {
    return new Promise(function(resolve, reject) {
        var regulation = document.getElementById("regulation");
        var prodCatDropdown = document.getElementById("pro_cate");

        if (!regulation || !prodCatDropdown) {
            console.error("Error: 'regulation' or 'pro_cate' dropdown element not found.");
            reject("Missing elements");
            return;
        }

        prodCatDropdown.innerHTML = '';

        var appCategoryId = document.getElementById("application_category_id");
        var applicationValue = document.getElementById("application_id").value;

        rpc.query({
            model: 'sgs.application',
            method: 'get_product_category_and_regulation',
            args: [regulation.value, null],
        }).then(function(response) {
            var defaultOption = document.createElement("option");
            defaultOption.value = '';
            defaultOption.text = 'Select Product Category';
            prodCatDropdown.appendChild(defaultOption);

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

            if (applicationValue && appCategoryId) {
                var applicationcatid = appCategoryId.value;
                if (applicationcatid) {
                    prodCatDropdown.value = applicationcatid;
                }
            }

            resolve();
        }).catch(function(error) {
            console.error("Error fetching product categories:", error);
            reject(error);
        });
    });
}



        function autoFillRegulationField() {
            var prodCatId = document.getElementById("pro_cate").value; // Selected Product Category ID
            console.log(prodCatId,'current product_cat')
            var regulationDropdown = document.getElementById("regulation");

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
                    console.log(regulationDropdown.value,'regulationDropdown')
                    updateSectionField();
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







 function populateSubCategoryDropdown() {
            return new Promise(function(resolve, reject) {
                var prodCatValue = $("#pro_cate").val();
                var subCatDropdown = $("#sub_cate");

                subCatDropdown.empty().append('<option value="">Select Sub Category</option>');



                rpc.query({
                    model: 'sgs.application',
                    method: 'get_sub_categories_and_product_category',
                    args: [prodCatValue],
                }).then(function(response) {
                    response.sub_categories.forEach(function(subCat) {
                        subCatDropdown.append(new Option(subCat.name, subCat.id));
                    });

                    var appSubCategoryId = $("#app_sub_category_id").val();
                    if (appSubCategoryId) {
                        subCatDropdown.val(appSubCategoryId);
                    }

                    resolve();
                }).catch(function(err) {
                    console.error("Error fetching subcategories:", err);
                    reject(err);
                });
            });
        }



function updateProductCategoryField() {
    var subCategoryId = document.getElementById("sub_cate").value;

    if (subCategoryId) {
        rpc.query({
            model: 'sgs.application',
            method: 'get_sub_categories_and_product_category',
            args: [null, subCategoryId], // Pass null for product category and subCategoryId for fetching product category
        }).then(function(response) {
            console.log("Product Category Retrieved:", response.product_category);

            var prodCatDropdown = document.getElementById("pro_cate");
            console.log(prodCatDropdown,'prodCatDropdown')

            if (prodCatDropdown) {
                var productCategory = response.product_category[0];

                if (productCategory) {
                    prodCatDropdown.value = productCategory.id;
                    autoFillRegulationField();

                    if (prodCatDropdown.value === productCategory.id.toString()) {
                        console.log(`Successfully set product category to: ${productCategory.name}`);
                    } else {
                        console.warn("Product category ID not found in dropdown options.");
                    }
                } else {
                    console.warn("No product category found in the response.");
                    prodCatDropdown.value = ''; // Reset if no product category is returned
                }
            }
        }).catch(function(error) {
            console.error("Error fetching product category:", error);
        });
    }
}


function updateSectionField() {
    var regulationId = document.getElementById("regulation").value;
    var sectionDropdown = document.getElementById("section");
    console.log(regulationId,'regulationId')
    console.log(sectionDropdown,'sectionDropdown')

    if (!sectionDropdown) {
        console.error("Section dropdown element not found.");
        return;
    }

    sectionDropdown.innerHTML = '';
    console.log("application_id",document.getElementById("application_id").value)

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

    }
else {
        console.warn("No regulation selected.");
        sectionDropdown.innerHTML = '<option value="">Select a regulation first</option>';
    }
}



    $(document).on("change", "#section", function() {
        console.log("Section dropdown changed");
        populateRegulationDropdown();
    });

    $(document).on("change", "#regulation", function() {
    console.log("Regulation dropdown changed");
    populateProductCategoryDropdown();
});





$(document).on("change", "#regulation", function() {
    console.log("Regulation dropdown changed");
    updateSectionField();
});





    $(document).on("change", "#pro_cate", function() {
        console.log("Product Category dropdown changed");
        populateSubCategoryDropdown();
        autoFillRegulationField();
    });

    $(document).on("change", "#sub_cate", function() {
        console.log("Sub Category dropdown changed");
        updateProductCategoryField();




    });

//    if ($("#section").length) {
//            console.log("Populating dropdowns on initial load");
//
//            populateSubCategoryDropdown()
////                .then(function() {
////                    return populateSubCategoryDropdown();
////                })
//
//                .catch(function(err) {
//                    console.error("Dropdown population sequence failed:", err);
//                });
//        } else {
//            console.warn("Dropdown elements not found during initial load.");
//        }

});

});