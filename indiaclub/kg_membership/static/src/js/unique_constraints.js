odoo.define('kg_membership.unique_constrains', function(require) {
    'use strict';

    var FormRenderer = require('web.FormRenderer');
    var core = require('web.core');
    var _t = core._t;

    FormRenderer.include({
        _onButtonSave: function () {
            var self = this;
            var member_name = this.state.data.member_name;

            // Check if a record with the same name already exists
            this._rpc({
                model: 'member.registration',
                method: 'search_count',
                args: [['member_name', '=', member_name]],
            }).then(function (count) {
                if (count > 0) {
                    self.trigger_up('field_changed', { dataPointID: 'member_name' });
                    self.validateField('member_name', '', { reason: _t('A record with the same name already exists.') });
                } else {
                    self._super.apply(self, arguments);
                }
            });
        },
    });
});