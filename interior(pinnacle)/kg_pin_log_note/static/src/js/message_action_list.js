/** @odoo-module **/
import { registerPatch } from '@mail/model/model_core';
import { attr, one } from '@mail/model/model_field';

registerPatch({
    name: 'MessageActionList',

    fields: {
        actionPinMessage: one('MessageAction', {
                compute() {
                    if (this.message) {
                        return {};
                    }
                    return clear();
                },
                inverse: 'messageActionListOwnerAsPinMessage',
            }),
    }
});
