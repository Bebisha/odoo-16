odoo.define('kg_sgs_application.application_form', function (require) {
    "use strict";

    var publicWidget = require('web.public.widget');

    publicWidget.registry.ApplicationForm = publicWidget.Widget.extend({
        selector: '#submitFormc, #CheckForm_2, #communication,#CertificateForm,#submitReadonlyForm', // Combine all selectors into one string
        events: {
            'submit': '_onSubmitForm',
        },

        _onSubmitForm: function(event){
            event.preventDefault();
            var formId = event.currentTarget.id;
            

            document.getElementById(formId).submit();
        },
    });

    return publicWidget.registry.ApplicationForm;
});
