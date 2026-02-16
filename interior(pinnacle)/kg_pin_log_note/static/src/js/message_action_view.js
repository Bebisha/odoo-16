/** @odoo-module **/
import { registerPatch } from '@mail/model/model_core';
import { attr, one } from '@mail/model/model_field';

registerPatch({
    name: 'MessageActionView',

    recordMethods: {

        onClick(ev) {
            switch (this.messageAction.messageActionListOwner) {
                case this.messageAction.messageActionListOwnerAsDelete:
                    this.update({ deleteConfirmDialog: {} });
                    break;
                case this.messageAction.messageActionListOwnerAsEdit:
                    this.messageAction.messageActionListOwner.messageView.startEditing();
                    break;
                case this.messageAction.messageActionListOwnerAsMarkAsRead:
                    this.messageAction.messageActionListOwner.message.markAsRead();
                    break;
                case this.messageAction.messageActionListOwnerAsReaction:
                    if (!this.reactionPopoverView) {
                        this.update({ reactionPopoverView: {} });
                    } else {
                        this.update({ reactionPopoverView: clear() });
                    }
                    break;
                case this.messageAction.messageActionListOwnerAsReplyTo:
                    markEventHandled(ev, 'MessageActionList.replyTo');
                    this.messageAction.messageActionListOwner.messageView.replyTo();
                    break;
                case this.messageAction.messageActionListOwnerAsToggleCompact:
                    this.messageAction.messageActionListOwner.update({ isCompact: !this.messageAction.messageActionListOwner.isCompact });
                    break;
                case this.messageAction.messageActionListOwnerAsToggleStar:
                    this.messageAction.messageActionListOwner.message.toggleStar();
                    break;
                case this.messageAction.messageActionListOwnerAsPinMessage:
                    this.messageAction.messageActionListOwner.message.togglePinMessage();
                    break;
            }
        },

    },

    fields: {

        classNames:{
                compute() {
                const classNames = [];
                classNames.push(this.paddingClassNames);
                switch (this.messageAction.messageActionListOwner) {
                    case this.messageAction.messageActionListOwnerAsDelete:
                        classNames.push('fa fa-lg fa-trash o_MessageActionView_actionDelete');
                        break;
                    case this.messageAction.messageActionListOwnerAsPinMessage:
                        classNames.push('fa fa-lg fa-thumb-tack o_MessageActionView_actionPinMessage');
                        if (this.messageAction.messageActionListOwner.message.isPinned) {
                            classNames.push('PinnedMessageActive');
                        }
                        break;
                    case this.messageAction.messageActionListOwnerAsEdit:
                        classNames.push('fa fa-lg fa-pencil o_MessageActionView_actionEdit');
                        break;
                    case this.messageAction.messageActionListOwnerAsMarkAsRead:
                        classNames.push('fa fa-lg fa-check o_MessageActionView_actionMarkAsRead');
                        break;
                    case this.messageAction.messageActionListOwnerAsReaction:
                        classNames.push('fa fa-lg fa-smile-o o_MessageActionView_actionReaction');
                        break;
                    case this.messageAction.messageActionListOwnerAsReplyTo:
                        classNames.push('fa fa-lg fa-reply o_MessageActionView_actionReplyTo');
                        break;
                    case this.messageAction.messageActionListOwnerAsToggleCompact:
                        classNames.push('fa fa-lg fa-ellipsis-h o_MessageAction_actionToggleCompact');
                        break;
                    case this.messageAction.messageActionListOwnerAsToggleStar:
                        classNames.push('fa fa-lg o_MessageActionView_actionToggleStar');
                        if (this.messageAction.messageActionListOwner.message.isStarred) {
                            classNames.push(`fa-star o_MessageActionView_actionToggleStar_active`);
                        } else {
                            classNames.push('fa-star-o');
                        }
                        break;
                }
                return classNames.join(' ');
            },
        },

    }
});