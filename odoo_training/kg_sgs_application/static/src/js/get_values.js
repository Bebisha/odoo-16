odoo.define('kg_sgs_application.Many2many_tag', function (require) {
    'use strict';

    var PublicWidget = require('web.public.widget');

    var Many2manyTagWidget = PublicWidget.Widget.extend({
        selector: '.new-get_data',

        start: function () {
            this._super.apply(this, arguments);
            this.initializeSelect2();
        },

        initializeSelect2: function () {
            $('.js-partner-basic-multiple').select2();
        },
    });

    PublicWidget.registry.Many2many_tag = Many2manyTagWidget;

    return Many2manyTagWidget;
});

