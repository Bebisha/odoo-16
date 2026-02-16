odoo.define('kg_indiaclub_pos.InvoiceButton', function (require) {
    'use strict';

    const InvoiceButton = require('point_of_sale.InvoiceButton');
    const Registries = require('point_of_sale.Registries');

    const KgPosInvoiceButton = (InvoiceButton_) =>
        class extends InvoiceButton_ {
            async _downloadInvoice(orderId) {
                try {
                    const [orderWithInvoice] = await this.rpc({
                        method: 'read',
                        model: 'pos.order',
                        args: [orderId, ['account_move']],
                        kwargs: { load: false },
                    });
                    if (orderWithInvoice && orderWithInvoice.account_move) {
                        await this.env.legacyActionManager.do_action('tax_invoice.action_report_member_invoice', {
                            additional_context: {
                                active_ids: [orderWithInvoice.account_move],
                            },
                        });
                    }
                } catch (error) {
                    if (error instanceof Error) {
                        throw error;
                    } else {
                        // NOTE: error here is most probably undefined
                        this.showPopup('ErrorPopup', {
                            title: this.env._t('Network Error'),
                            body: this.env._t('Unable to download invoice.'),
                        });
                    }
                }
            }
        };

    Registries.Component.extend(InvoiceButton, KgPosInvoiceButton);

    return PaymentScreen;
});