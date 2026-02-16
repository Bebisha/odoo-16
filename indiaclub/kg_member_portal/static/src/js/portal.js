odoo.define('kg_member_portal.portal', function (require) {
"use strict";

const publicWidget = require('web.public.widget');
const field_utils = require('web.field_utils');

publicWidget.registry.MemberPortal = publicWidget.Widget.extend({
    selector: '.membership_wrapper',
    events: {
        'click .item_select': '_onClickItemSelect',
        'click .submit-form': '_submitForm',
        'change .item_qty': '_computePrice',
        'change .price': '_onPriceChange',
    },

    custom_events: {
        qty_changed: '_onChangePrice',
    },

    async start() {
        // call the _computePrice() to update the prices with tax.

        var def = this._super.apply(this, arguments);
        this.$el.find('.item_qty').trigger('change');
        const selectedTrItems = $('.tr_item.selected');
        var self = this
        selectedTrItems.each(function() {
            self._toggleSelection($(this));
        });
        await this.$el.find('.membership_list_wrap').removeClass('d-none');
        return def;
    },

    _formatAmount: function (amount) {
        const $form = $('#submit_form');
        const currencyId = parseInt($form.find('input[name="currency_id"]').val())
        var format_options = {currency_id: currencyId};
        const formattedAmount = field_utils.format.monetary(amount, {}, format_options);
        return formattedAmount
    },

    _onChangePrice: function (ev) {
       const selectedTrItems = $('.tr_item.selected');
       var totalPrice = 0.0;
       selectedTrItems.each(function() {
            var price = $(this).find('.price').val();
            var price = parseFloat(price.replace(',', ''));
            if (!isNaN(price)) {
                totalPrice += price;
            }
        });
        totalPrice = this._formatAmount(totalPrice)
        $('.total').text(totalPrice);
       const $btn = $('.submit-form');
       const $total = $('.total');
       if (selectedTrItems.length) {
            $btn.prop('disabled', false);
       } else {
            $btn.prop('disabled', true);
       }
    },

    _onPriceChange: function (ev) {
       this.trigger_up('qty_changed');
    },

    _onClickItemSelect: function (ev) {
       var parent = $(ev.currentTarget).parent();
       if (!parent.hasClass('freeze')) {
         parent.toggleClass('selected');
       }
       this._toggleSelection(parent);
    },

    _toggleSelection: function ($el) {
       if ($el.hasClass('selected')) {
            $el.find('.material-icons-outlined').text('check_box');
       } else {
            $el.find('.material-icons-outlined').text('check_box_outline_blank');
       }
       this.trigger_up('qty_changed');
    },

    async _computePrice (ev) {
       var $el = $(ev.currentTarget);
       var $parent = $el.parent();
       var $form = $(ev.currentTarget).parents('#submit_form');

       const productId = parseInt($parent.data('pr'));
       const price = parseFloat($parent.data('pri'));
       const taxes = $parent.data('tx');
       const currency = parseInt($parent.data('curr'));
//       const qty = 1
       const qty = parseFloat($parent.find(`select[name=${"qty_" + productId}]`).val());
       const partnerId = parseInt($form.find('input[name="partner_id"]').val());
       const self = this
       await this._rpc({
            route: '/membership/renew/get_price',
            params: {
                taxes: taxes,
                price_unit: price,
                quantity: qty,
                product_id: productId,
                partner_id: partnerId,
            },
         }).then(function (price) {
            var format_options = {currency_id: currency};
            const amount = self._formatAmount(price)
            $parent.find('.price').val(amount)
            $parent.find('.item_price .oe_currency_value').text(amount)
            self.trigger_up('qty_changed');
        });
        this._onPriceChange();
    },

    async _submitForm (ev) {
        ev.preventDefault();
        ev.stopPropagation();

        var $button = $(ev.currentTarget);
        $button.prepend('<i class="fa fa-circle-o-notch fa-spin"></i> ');
        $button.prop('disabled', true);

        const $form = $('#submit_form');
        const partner_id = $form.find('input[name="partner_id"]').val();
        const child = $form.find('input[name="child"]').val();
        const selectedTrItems = $('.tr_item.selected');
        const data = [];
        selectedTrItems.each(function() {
            var product = $(this).data('pr');
            if (product) {
                var qty = $(this).find(`select[name=${"qty_" + product}]`).val();
                var price = $(this).find(`input[name=${"unit_price_" + product}]`).val();
                var price = parseFloat(price.replace(',', ''));
                var taxes = $(this).data('tx');
                data.push({product: product, qty: qty, price: price, taxes: taxes});
            }
        });

        await this._rpc({
            route: '/membership/renew/confirm',
            params: {
                'invoice_lines': data,
                'partner_id': partner_id,
                'child': child,
            },
         }).then(function (res) {
            window.location.href = res.redirect_url;
        });
    },


});

return publicWidget.registry.MemberPortal;

});
