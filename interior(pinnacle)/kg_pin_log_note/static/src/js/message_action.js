/** @odoo-module **/
import { registerPatch } from '@mail/model/model_core';
import { attr, one } from '@mail/model/model_field';

registerPatch({
    name: 'MessageAction',
    fields: {

        messageActionListOwner:{
                compute() {
                    if (this.messageActionListOwnerAsPinMessage) {
                        return this.messageActionListOwnerAsPinMessage;
                    }
                    return this._super();
                },
            },

            messageActionListOwnerAsPinMessage: one('MessageActionList', {
                identifying: true,
                inverse: 'actionPinMessage',
            }),

    }
});
