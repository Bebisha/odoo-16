/* Copyright (c) 2016-Present Webkul Software Pvt. Ltd. (<https://webkul.com/>) */
/* See LICENSE file for full copyright and licensing details. */
odoo.define("payment_ccavenue_checkout.ccavenue_iframe_checkout", function (
  require
) {
  "use strict";

  var ajax = require("web.ajax");
  var core = require("web.core");
  var Widget = require("web.Widget");

  var qweb = core.qweb;
  var _t = core._t;

  if ($.blockUI) {
    $.blockUI.defaults.css.border = "0";
    $.blockUI.defaults.css["background-color"] = "";
    $.blockUI.defaults.overlayCSS["opacity"] = "0.9";
  }

  var PaymentCCAvenueCheckout = Widget.extend({
    init: function () {
      this.$form = $('form[provider="ccavenue_checkout"]');
      this.formData = this._getFormData();
      this.start();
    },

    start: function () {
      var self = this;
      console.log("cc avenue start");
      self._initBlockUI(_t("Loading CCAvenue Iframe ..."));
      return ajax
        .loadXML(
          "/payment_ccavenue_checkout/static/src/xml/ccavenue_iframe.xml",
          qweb
        )
        .then(function () {
          self._initBlockUI(_t("Processing CCAvenue..."));
          var $modal_html = $(
            qweb.render("payment_ccavenue_checkout.modal_iframe", {})
          );
          $modal_html
            .appendTo($("body"))
            .modal({ keyboard: false, backdrop: "static" });
          $("#cc_avenue_iframe_modal").on("hidden.bs.modal", function () {
            $("#cc_avenue_iframe_modal").remove();
          });
          if (self.formData.tx_url) {
            $("iframe#ccavenue_paymentIFrame").attr(
              "src",
              self.formData.tx_url
            );
            $("iframe#ccavenue_paymentIFrame").on("load", function () {
              window.addEventListener(
                "message",
                function (e) {
                  $("#ccavenue_paymentIFrame").css(
                    "height",
                    e.data["newHeight"] + "px"
                  );
                },
                false
              );
            });
          } else {
            console.error("Transaction Url is missing:");
          }
        });
    },

    _getFormData: function () {
      var data = {};
      console.log("cc avenue form data");
      this.$form.find("input").each(function () {
        data[$(this).attr("name")] = $(this).val();
      });
      return data;
    },

    _initBlockUI: function (message) {
      if ($.blockUI) {
        $.blockUI({
          message:
            '<h2 class="text-white"><img src="/web/static/src/img/spin.png" class="fa-pulse"/>' +
            "    <br />" +
            message +
            "</h2>",
        });
      }
      $("#o_payment_form_pay").attr("disabled", "disabled");
    },
  });
  new PaymentCCAvenueCheckout();
});
