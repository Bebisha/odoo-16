odoo.define('pos_all_orders.PaymentAllOrders', function (require) {
    'use strict';

    const { parse } = require('web.field_utils');
    const PosComponent = require('point_of_sale.PosComponent');
    const NumberBuffer = require('point_of_sale.NumberBuffer');
    const { useListener } = require("@web/core/utils/hooks");
    const Registries = require('point_of_sale.Registries');
    const { isConnectionError } = require('point_of_sale.utils');
    const utils = require('web.utils');

    class PaymentAllOrders extends PosComponent {
        setup() {
            super.setup();
            useListener('delete-payment-line', this.deletePaymentLine);
            useListener('select-payment-line', this.selectPaymentLine);
            useListener('new-payment-line', this.addNewPaymentLine);
            useListener('update-selected-paymentline', this._updateSelectedPaymentline);
            this.payment_methods_from_config = this.env.pos.payment_methods.filter(method => this.env.pos.config.payment_method_ids.includes(method.id));
            NumberBuffer.use(this._getNumberBufferConfig);
            useListener('pay-button-clicked', this.onPayClick);
            this.currentOrder.paymentlines.forEach(line => {
                this.currentOrder.remove_paymentline(line);
            });
        }

        async onPayClick() {
            const order = this.props.order;
            const backendOrderId = order.backendId || order.id;

            if (!backendOrderId) {
                this.showPopup('ErrorPopup', {
                    title: this.env._t("Missing Order"),
                    body: this.env._t("Cannot find the backend order ID."),
                });
                return;
            }

            const selectedPaymentLine = this.selectedPaymentLine;
            if (!selectedPaymentLine) {
                this.showPopup('ErrorPopup', {
                    title: this.env._t("No Payment Method"),
                    body: this.env._t("Please select a payment method."),
                });
                return;
            }

            try {

                const wizardId = await this.rpc({
                    model: 'pos.make.payment',
                    method: 'create',
                    args: [{
                        payment_method_id: selectedPaymentLine.payment_method.id,
                        amount: selectedPaymentLine.amount,
                    }],
                    context: {
                        active_id: backendOrderId,
                    },
                });

                const result = await this.rpc({
                    model: 'pos.make.payment',
                    method: 'check',
                    args: [[wizardId]],
                    context: {
                        active_id: backendOrderId,
                    },
                });

                await this.rpc({
                    model: 'pos.order',
                    method: 'write',
                    args: [
                        [backendOrderId],
                        {
                            closing_outlet: this.env.pos.config.id,
                        },
                    ],
                });

                if (result && result.type === 'ir.actions.act_window_close') {
                    this.showScreen('ProductScreen');
                }
            } catch (error) {
                console.error('❌ Payment error:', error);
                this.showPopup('ErrorPopup', {
                    title: this.env._t("Payment Error"),
                    body: error.message || this.env._t("Something went wrong."),
                });
            }
        }

        get _getNumberBufferConfig() {
            let config = {
                nonKeyboardInputEvent: 'input-from-numpad',
                triggerAtInput: 'update-selected-paymentline',
            };
            const hasCashPaymentMethod = this.payment_methods_from_config.some(method => method.type === 'cash');
            if (!hasCashPaymentMethod) {
                config['maxValue'] = this.currentOrder.get_due();
                config['maxValueReached'] = this.showMaxValueError.bind(this);
            }
            return config;
        }

        get currentOrder() {
            return this.props.selectedOrder || this.env.pos.get_order();
        }

        get paymentLines() {
            return this.currentOrder.get_paymentlines();
        }

        get selectedPaymentLine() {
            return this.currentOrder.selected_paymentline;
        }

        showMaxValueError() {
            this.showPopup('ErrorPopup', {
                title: this.env._t('Maximum value reached'),
                body: this.env._t('The amount cannot be higher than the due amount if you don\'t have a cash payment method configured.'),
            });
        }
//         addNewPaymentLine({ detail: paymentMethod }) {
//            // original function: click_paymentmethods
//            let result = this.currentOrder.add_paymentline(paymentMethod);
//            if (result){
//                NumberBuffer.reset();
//                return true;
//            }
//            else{
//                this.showPopup('ErrorPopup', {
//                    title: this.env._t('Error'),
//                    body: this.env._t('There is already an electronic payment in progress.'),
//                });
//                return false;
//            }
//        }

        addNewPaymentLine({ detail: paymentMethod }) {
            let result = this.currentOrder.add_paymentline(paymentMethod);
            const order = this.props.order;

            if (result) {
                // Get the amount from the backend order
                const amount = order.amount_total || 0;

                // Set the amount on the newly added payment line
                const paymentLine = this.currentOrder.selected_paymentline;
                if (paymentLine) {
                    paymentLine.set_amount(amount);
                }

                NumberBuffer.reset();
                return true;
            } else {
                this.showPopup('ErrorPopup', {
                    title: this.env._t('Error'),
                    body: this.env._t('There is already an electronic payment in progress.'),
                });
                return false;
            }
        }

        _updateSelectedPaymentline() {
            if (this.paymentLines.every(line => line.paid)) {
                this.currentOrder.add_paymentline(this.payment_methods_from_config[0]);
            }
            if (!this.selectedPaymentLine) return;
            const payment_terminal = this.selectedPaymentLine.payment_method.payment_terminal;
            if (payment_terminal && !['pending', 'retry'].includes(this.selectedPaymentLine.get_payment_status())) {
                return;
            }
            if (NumberBuffer.get() === null) {
                this.deletePaymentLine({ detail: { cid: this.selectedPaymentLine.cid } });
            } else {
                this.selectedPaymentLine.set_amount(NumberBuffer.getFloat());
            }
        }

        deletePaymentLine(event) {
            const { cid } = event.detail;
            const line = this.paymentLines.find(line => line.cid === cid);
            if (['waiting', 'waitingCard', 'timeout'].includes(line.get_payment_status())) {
                line.set_payment_status('waitingCancel');
                line.payment_method.payment_terminal.send_payment_cancel(this.currentOrder, cid).then(() => {
                    this.currentOrder.remove_paymentline(line);
                    NumberBuffer.reset();
                    this.render(true);
                });
            } else if (line.get_payment_status() !== 'waitingCancel') {
                this.currentOrder.remove_paymentline(line);
                NumberBuffer.reset();
                this.render(true);
            }
        }

        selectPaymentLine(event) {
            const { cid } = event.detail;
            const line = this.paymentLines.find(line => line.cid === cid);
            this.currentOrder.select_paymentline(line);
            NumberBuffer.reset();
            this.render(true);
        }

        async validateOrder(isForceValidate) {
            if (await this._isOrderValid(isForceValidate)) {
                for (let line of this.paymentLines) {
                    if (!line.is_done()) this.currentOrder.remove_paymentline(line);
                }
                await this._finalizeValidation();
            }
        }

        async _finalizeValidation() {
            this.currentOrder.initialize_validation_date();
            for (let line of this.paymentLines) {
                if (!line.amount === 0) {
                    this.currentOrder.remove_paymentline(line);
                }
            }
            this.currentOrder.finalized = true;
            await this.env.pos.push_single_order(this.currentOrder);
            this.showScreen('ProductScreen');
        }

        async _isOrderValid() {
            if (this.currentOrder.get_orderlines().length === 0) {
                this.showPopup('ErrorPopup', {
                    title: this.env._t('Empty Order'),
                    body: this.env._t('There must be at least one product in your order before it can be validated.'),
                });
                return false;
            }
            if (this.currentOrder.electronic_payment_in_progress()) {
                this.showPopup('ErrorPopup', {
                    title: this.env._t('Pending Electronic Payments'),
                    body: this.env._t('There is a pending electronic payment. Please complete it or cancel it before validating.'),
                });
                return false;
            }
            if (this.currentOrder.get_total_with_tax() !== 0 && this.currentOrder.get_paymentlines().length === 0) {
                this.showNotification(this.env._t('Select a payment method to validate the order.'));
                return false;
            }
            return true;
        }
        back() {
            var session = this.env.pos.config.current_session_id[0]
            var self = this;
            this.rpc({
                model: 'pos.session',
                method: 'get_all_order_config',
                args: [[]],
            }).then(function(result){
                if ( result.config == 'current_session'){
                    self.rpc({
                        model: 'pos.session',
                        method: 'get_all_order',
                        args: [[], {session: session}],
                    }).then(function(order){
                        self.showScreen('AllOrderScreen', {
                            orders: order,
                            pos: self.env.pos
                        });
                    });
                }
                else if ( result.config == 'past_order'){
                    self.showScreen('AllOrderScreen', {
                        orders: self.env.pos.pos_orders,
                        pos: self.env.pos
                    });
                }
                else if (result.config == 'last_n'){
                    self.rpc({
                        model: 'pos.session',
                        method: 'get_all_order',
                        args: [[], {session: session, n_days: result.n_days}],
                    }).then(function(order){
                        self.showScreen('AllOrderScreen', {
                            orders: order,
                            pos: self.env.pos
                        });
                    });
                }
                else{
                    self.showScreen('AllOrderScreen', {
                        orders: self.env.pos.pos_orders,
                        pos: self.env.pos
                    });
                }
            });
        }
    }

    PaymentAllOrders.template = 'PaymentAllOrders';
    Registries.Component.add(PaymentAllOrders);

    return PaymentAllOrders;
});
