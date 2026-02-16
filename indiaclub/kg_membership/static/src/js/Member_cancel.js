odoo.define('kg_membership.membership_cancel_submit', function(require){
    "use strict";
    var publicWidget = require('web.public.widget');
    var core = require('web.core');
    var ajax = require('web.ajax');
    var rpc = require('web.rpc');
    const Dialog = require('web.Dialog');
    var _t = core._t;
    console.log("Cancel")

    publicWidget.registry.memberCancelForm = publicWidget.Widget.extend({
        selector: '#membership_cancel_form',
        events: {
                'change select[id="partner_id_cancel"]': '_onchange_partner_id',
                'click .member_cancel_submit': '_memCancelSubmit',
                'click .remove_line_cel': '_removeLineCel',
                'click .add_line_member': '_addLineCel',
        },


        _onchange_partner_id: async function (ev) {


            console.log("//////////////////////////")
            ev.preventDefault();
            var self = this;
            var partner = document.getElementById("partner_id_cancel").value;
            rpc.query({
                model: 'membership.cancellation',
                method: 'get_website_values',
                args: [partner],
            }).then(function(result) {
                console.log("result", result)
                category_id_cancel.value = result['membership_category_id'];
                category_id.value = result['membership_category'];
                date_joined.value = result['date_joined'];
//                date_expiry.value = result['expiry_date'];
                membership_no.value = result['membership_no'];

                $('.member_cancel_line').empty();
        _.forEach(result['dependent_lines'], function(p) {
                    var $new_row = $('.add_extra_member_cancel').clone(true);
                    $new_row.removeClass('d-none');
                    $new_row.removeClass('add_extra_member_cancel');
                    $new_row.addClass('member_cancel_line');
                    $new_row.insertBefore($('.add_extra_member_cancel'));


        _.each($new_row.find('td'), function(val) {
                           console.log("++++++", p['dependent_type'])
                            $(val).find('input[name="member_name"]').attr('value', p['member_name']);
                            $(val).find('input[name="sur_name"]').attr('value', p['sur_name']);
                            $(val).find('input[name="membership_num"]').attr('value', p['membership_num']);
                            $(val).find('input[name="dob"]').attr('value', p['dob']);
//                            $(val).find('input[name="dob"]').attr('value', p['dob']);
//                            $(val).find('input[name="age"]').attr('value', p['age']);
                            $(val).find('select[name="dependent_type"]').val(p['dependent_type']);

                            var $memberNameInput = $(val).find('input[name="member_name"]');
                            $memberNameInput.attr('readonly', true); // Set the input field as read-only
                            $memberNameInput.css('background-color', 'transparent');

                            var $surNameInput = $(val).find('input[name="sur_name"]');
                            $surNameInput.prop('readonly', true); // Set the sur_name input field as read-only
                            $surNameInput.css('background-color', 'transparent'); // (Optional) Set the sur_name input field background color to transparent

                            var $dependentTypeSelect = $(val).find('select[name="dependent_type"]');
                            $dependentTypeSelect.prop('disabled', true); // Disable the dependent_type select field
                            $dependentTypeSelect.css('background-color', 'transparent'); // (Optional) Set the dependent_type select field background color to transparent

                            var $membershipNoInput = $(val).find('input[name="membership_num"]');
                            $membershipNoInput.prop('readonly', true); // Set the membership_num input field as read-only
                            $membershipNoInput.css('background-color', 'transparent');
                        });
//                    line_count++;
//                    $('.member_cancellation_table > tbody > tr.member_cancel_line > td').append('<tr><td><div class="d-flex"><input type="text" name="member_name" t-att-value="'+p['member_name']+'" class="form-control" id="member_name"/></div></td></tr>');
                });
//                _.each(result['dependent_lines']), function(val) {
//                    console.log("&&&", val)
//                });

            });
        },



        _addLineCel: async function (ev) {
            var $new_row = $('.add_extra_member_cancel').clone(true);
            $new_row.removeClass('d-none');
            $new_row.removeClass('add_extra_member_cancel');
            $new_row.addClass('member_cancel_line');
            $new_row.insertBefore($('.add_extra_member_cancel'));
            _.each($new_row.find('td'), function(val) {
                $(val).find('input').attr('required', 'required');
            });
        },

        _removeLineCel: async function (ev) {
            var self = this;
            console.log("REMOVEEEEEEEEE")
            $(ev.currentTarget).closest('.member_cancel_line').remove();
        },

        _memCancelSubmit: async function (ev) {

          var nameField = document.getElementById("partner_id_cancel");
          var closing_reasonField = document.getElementById("closing_reason");
          var closing_dateField = document.getElementById("closing_date");


          if (nameField.value.trim() === "") {
            alert("Please enter your name!");
          }

          else if (closing_dateField.value.trim() === "") {
            alert("Please enter Cancellation Date!");
          }
          else if (closing_reasonField.value.trim() === "") {
            alert("Please enter Cancellation Reason!");
          }

            console.log("_onApplicationSubmit")
            ev.preventDefault();
            var self = this;
            var values = await self.DataSave();
            console.log("values", values)
            ajax.jsonRpc(
                '/membercancel/create/submit', 'call', values
            ).then(function (json_data) {
                window.location.href = "/membercancel/form/submit";
             });
          },

        DataSave: async function() {

//         function validateForm() {
//          var requiredField = document.getElementById("partner_id_cancel");
//          if (requiredField.value == "") {
//            var warningDiv = document.createElement("div");
//            warningDiv.innerHTML = "This field is required.";
//            requiredField.parentNode.appendChild(warningDiv);
//            return false;
//          }
//          return true;
//        }

            var self = this;

            var form = $('#cancellation_form');
            var values = {};
            var serialize_form = form.serializeArray();
            console.log("======", serialize_form)
            var depend_members = [];
            _.each($('.member_cancellation_table > tbody > tr.member_cancel_line'), function(row) {
            console.log("$(row)", $(row))
                let member_name = $(row).find('input[name="member_name"]').val();
                let surname = $(row).find('input[name="sur_name"]').val();
                let membership_num = $(row).find('input[name="membership_num"]').val();
                let dob = $(row).find('input[name="dob"]').val();
//                let age = $(row).find('input[name="age"]').val();
                let dependent_type = $(row).find('select[name="dependent_type"]').val();

                depend_members.push({
                    'member_name': member_name,
                    'surname': surname,
                    'membership_num' : membership_num,
//                    'dob': dob,
//                    'age': age,
                    'dependent_type': dependent_type,
                });
            });
            values['depend_members'] = depend_members

            let partner_id_cancel = $(form).find('select[name="partner_id_cancel"]').val();
            let category_id_cancel = $(form).find('select[name="category_id_cancel"]').val();
            let membership_no = $(form).find('input[name="membership_no"]').val();
            let date_joined = $(form).find('input[name="date_joined"]').val();
//            let date_expiry = $(form).find('input[name="date_expiry"]').val();
            let closing_date = $(form).find('input[name="closing_date"]').val();
            let closing_reason = $(form).find('select[name="closing_reason"]').val();
            let remarks = $(form).find('input[name="remarks"]').val();


            values['partner_id_cancel'] = partner_id_cancel
            values['category_id_cancel'] = category_id_cancel
            values['membership_no'] = membership_no
            values['date_joined'] = date_joined
//            values['date_expiry'] = date_expiry
            values['closing_date'] = closing_date
            values['closing_reason'] = closing_reason
            values['remarks'] = remarks

            return new Promise(function(resolve, reject) {
                resolve(values);
                console.log("cancel-values",values)
            });
        },

    });
//    $(".add_line_member").click(function (){
//        var $new_row = $('.add_extra_member_cancel').clone(true);
//        $new_row.removeClass('d-none');
//        $new_row.removeClass('add_extra_member_cancel');
//        $new_row.addClass('member_cancel_line');
//        $new_row.insertBefore($('.add_extra_member_cancel'));
//        _.each($new_row.find('td'), function(val) {
//            $(val).find('input').attr('required', 'required');
//            });
//    });
});