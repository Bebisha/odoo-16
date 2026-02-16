/** @odoo-module **/
import { registerPatch } from '@mail/model/model_core';

registerPatch({
    name: 'MessageView',
    recordMethods: {

       getPinnedMessage(){
            return this.message.isPinned
       },

    }
});