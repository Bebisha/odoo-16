/* Copyright (c) 2016-Present Webkul Software Pvt. Ltd. (<https://webkul.com/>) */
/* See LICENSE file for full copyright and licensing details. */
odoo.define("payment_ccavenue_checkout.ccavenue_payment_form", function (
  require
) {
  "use strict";

  var PaymentForm = require("payment.payment_form");

  PaymentForm.include({
    radioClickEvent: function (ev) {
      // radio button checked when we click on entire zone(body) of the payment acquirer
      var button = $("#o_payment_form_pay");
      button.attr("disabled", false);
      button.children(".fa").addClass("fa-lock");
      button.find("span.o_loader").remove();
      return this._super.apply(this, arguments);
    },
  });
});
