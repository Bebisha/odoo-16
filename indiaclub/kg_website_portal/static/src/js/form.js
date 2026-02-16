odoo.define('kg_website_portal.membership_renewal_submit', function(require){
    "use strict";
    var publicWidget = require('web.public.widget');
    var core = require('web.core');
    var ajax = require('web.ajax');
    var rpc = require('web.rpc');
    const Dialog = require('web.Dialog');
    var _t = core._t;

    publicWidget.registry.claimUploadForm = publicWidget.Widget.extend({
        selector: '#membership_renewal_form',
        events: {
               'click .membership_renewal_submit': '_memRenewalSubmit',
               'click .remove_line': '_removeLine',
               'change select[id="partner_id"]': '_onchange_partner_id',
               'change select[id="depend_partner"]': '_onchange_depend_partner_id',
        },

        _onchange_partner_id: async function (ev) {
            console.log("//////////////////////////")
            ev.preventDefault();
            var self = this;
            var member = document.getElementById("partner_id").value;
                    console.log("mmmmm")
		        rpc.query({
                        model:'membership.renewal',
                        method: 'get_values_for_website',
                        args: [member],
                        }).then(function (result) {
                        console.log("Result Renewal",result)
                            membership_no.value =result['membership_no'];
                            prev_membership_no.value =result['membership_no'];
                            prev_category_id.value =result['membership_category'];
                            prev_membership_expiry_date.value =result['prev_membership_expiry_date'];
                            $('.member_renewal_line').empty();
                            _.forEach(result['dependent_lines'], function(p) {
                                var $new_row = $('.add_extra_member_renewal').clone(true);
                                $new_row.removeClass('d-none');
                                $new_row.removeClass('add_extra_member_renewal');
                                $new_row.addClass('member_renewal_line');
                                $new_row.insertBefore($('.add_extra_member_renewal'));
                                _.each($new_row.find('td'), function(val) {
                                        $(val).find('input[name="member_name"]').attr('value', p['member_name']);
                                        $(val).find('input[name="sur_name"]').attr('value', p['sur_name']);
                                        $(val).find('input[name="membership_no"]').attr('value', p['membership_no']);
                                        $(val).find('input[name="dob"]').attr('value', p['dob']);
//                                        $(val).find('input[name="age"]').attr('value', p['age']);
                                        $(val).find('select[name="dependent_type"]').val(p['dependent_type']);
                                    });
            //                    line_count++;
            //                    $('.member_cancellation_table > tbody > tr.member_cancel_line > td').append('<tr><td><div class="d-flex"><input type="text" name="member_name" t-att-value="'+p['member_name']+'" class="form-control" id="member_name"/></div></td></tr>');
                            });
        });
        },
        _onchange_depend_partner_id: async function (ev) {
            var member = document.getElementById("depend_partner").value;
            console.log("NNNNNNNNNNN")
            rpc.query({
                    model:'membership.renewal',
                    method: 'get_values_for_website',
                    args: [member],
                    }).then(function (result) {
                        depend_member_no.value =result['membership_no'];
                        dep_member_type.value =result['membership_category'];
                });
        },

         _removeLine: async function (ev) {
            var self = this;
            $(ev.currentTarget).closest('.project_cost_line').remove();
        },

        _memRenewalSubmit: async function (ev) {
            console.log("_onApplicationSubmit")
            ev.preventDefault();
            var self = this;
            var values = await self.DataSave();
            console.log("values", values)
            ajax.jsonRpc(
                '/Membership/submit', 'call', values
            ).then(function (json_data) {
                window.location.href = "/thankyou/member/";
             });
          },


         DataSave: async function() {

          var nameField = document.getElementById("partner_id");
          if (nameField.value.trim() === "") {
            alert("Please select name!");
          }
          var categoryField = document.getElementById("category_id");
          if (categoryField.value.trim() === "") {
            alert("Please select category!");
          }
          var membership_noField = document.getElementById("membership_no");
          if (membership_noField.value.trim() === "") {
            alert("Please enter your Membership No!");
          }
          var membership_expiry_dateField = document.getElementById("membership_expiry_date");
          if (membership_expiry_dateField.value.trim() === "") {
            alert("Please enter Membership Expiry Date!");
          }
          var rejoin_dateField = document.getElementById("rejoin_date");
          if (rejoin_dateField.value.trim() === "") {
            alert("Please enter your rejoining date!");
          }

            var self = this;

            var form = $('#renewal_form');
            var values = {};
            var serialize_form = form.serializeArray();
            console.log("======", serialize_form)
            var depend_members = [];
            _.each($('.member_renewal_table > tbody > tr.member_renewal_line'), function(row) {
            console.log("$(row)", $(row))
                let member_name = $(row).find('input[name="member_name"]').val();
                let surname = $(row).find('input[name="sur_name"]').val();
                let membership_no = $(row).find('input[name="membership_no"]').val();
                let dob = $(row).find('input[name="dob"]').val();
//                let age = $(row).find('input[name="age"]').val();
                let dependent_type = $(row).find('select[name="dependent_type"]').val();

                depend_members.push({
                    'member_name': member_name,
                    'surname': surname,
                    'membership_no' : membership_no,
                    'dob': dob,
//                    'age': age,
                    'dependent_type': dependent_type,
                });
            });
            values['depend_members'] = depend_members

            let membership_no = $(form).find('input[name="membership_no"]').val();
            let partner_id = $(form).find('select[name="partner_id"]').val();
            let club_member = $(form).find('input[name="club_member"]').val();
            let category_id = $(form).find('select[name="category_id"]').val();
            let membership_expiry_date = $(form).find('input[name="membership_expiry_date"]').val();
            let rejoin_date = $(form).find('input[name="rejoin_date"]').val();
            let no_of_month = $(form).find('input[name="no_of_month"]').val();
            let prev_club_member = $(form).find('input[name="prev_club_member"]').val();
            let prev_category_id = $(form).find('select[name="prev_category_id"]').val();
            let prev_membership_no = $(form).find('input[name="prev_membership_no"]').val();
            let prev_membership_expiry_date = $(form).find('input[name="prev_membership_expiry_date"]').val();
            let prev_club_total_invoice_amount = $(form).find('input[name="prev_club_total_invoice_amount"]').val();

            values['membership_no'] = membership_no
            values['partner_id'] = partner_id
            values['club_member'] = club_member
            values['category_id'] = category_id
            values['membership_expiry_date'] = membership_expiry_date
            values['rejoin_date'] = rejoin_date
            values['no_of_month'] = no_of_month
            values['prev_club_member'] = prev_club_member
            values['prev_category_id'] = prev_category_id
            values['prev_membership_no'] = prev_membership_no
            values['prev_membership_expiry_date'] = prev_membership_expiry_date
            values['prev_club_total_invoice_amount'] = prev_club_total_invoice_amount

//            rpc.query({
//                        model:'membership.renewal',
//                        method: 'create_renewal_form',
//                        args: [values],
//                        }).then(function (result) {
//                            membership_no.value =result['membership_no'];
//                            prev_membership_no.value =result['membership_no'];
//                            prev_category_id.value =result['membership_category'];
//        });
            return new Promise(function(resolve, reject) {
                resolve(values);
            });
        },

    });

});