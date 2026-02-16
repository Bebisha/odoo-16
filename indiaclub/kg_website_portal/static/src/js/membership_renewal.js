odoo.define('kg_website_portal.member_renewal', function (require) {
'use strict';
var core = require('web.core');
var rpc = require('web.rpc');
var session = require('web.session');
var ajax = require('web.ajax');
var _t = core._t;
    $( document ).ready(function() {
        $(document).on('click', '#MemberRenewalEditModal', function(e){
            e.stopPropagation();
            e.preventDefault();
            var id = $(this).data('line');
            var start_date_val = $(this).parents('tr').find('.academic_start_date').text();
            $('#MemberRenewalEditModal'+id).modal();
            $('#MemberRenewalEditModal'+id).find("input[name='expiry_date']").val(start_date_val);
        });

        $(document).on('click', '.dependant_btn', function(e){
            console.log("BUTTTTTTTTT")
            e.stopPropagation();
            e.preventDefault();
            console.log("BUTTTTTTTTT111111")
            $('#myModaldependentmember').modal();
            $('#myModaldependentmember').find("h4[class='modal-title']").text("")
            $('#myModaldependentmember').find("h4[class='modal-title']").text(" Add Dependent Member")
            $('#myModaldependentmember').find('input,select,textarea').val('')
            console.log('#myModaldependentmember')
        });

        $(document).on('click', '#add_dependent_member', function(e){
            console.log("????????????????????????")
            var current_val=new Date()
            var target = $(this).parents('#myModaldependentmember');
            e.stopPropagation();
            e.preventDefault();
            console.log(target,">>>>>>>>>>.")
            var depend_partner = target.find("select[id='depend_partner']").val()
            var depend_partner_name = target.find("input[name='depend_partner']").val()
//            var depend_partner_name = target.find("select[name='depend_partner']").val()
            var member_no = target.find("input[id='depend_member_no']").val()
            var new_member_no = target.find("input[id='dep_new_member_no']").val()
            var dep_age = target.find("input[id='dep_age']").val()
            var dep_member_type = target.find("select[id='dep_member_type']").val()
            var expiry_date = target.find("input[name='expiry_date']").val()
            console.log(depend_partner_name,"::::::::::::::::::")

            rpc.query({
                        model:'membership.renewal',
                        method: 'load_dependent_values',
                        args: [depend_partner,member_no,new_member_no,dep_age,dep_member_type,expiry_date],
                        }).then(function(rec) {
                    $('.dependant_desc_table tr:last').after("<tr><td>"+rec['partner_name']+"</td><td>"+$.trim(member_no)+"</td><td>"+$.trim(new_member_no)+"</td><td>"+$.trim(dep_age)+"</td><td>"+$.trim(rec['category_name'])+"</td><td>"+$.trim(expiry_date)+"</td><td><button type='button' data-id="+rec['member_line_id']+" class='btn delete_membership'><i class='fa fa-trash'></i></button></td></tr>")
                    $('#myModaldependentmember').modal('hide')
//                    $('#myModaldependentmember').modal('clear')
//                    $('#myModaldependentmember').remove()
                        console.log("asd")
//                    $( "#myModaldependentmember" ).load(window.location.href + " #myModaldependentmember" );
//                        location.reload();
                });
        });

        $(document).on('click', '.delete_membership', function(e){
            var ele= $(this)
            e.stopPropagation();
            e.preventDefault();
            var id = parseInt($(this).data('id'));
            rpc.query({
                        model:'membership.renewal',
                        method: 'delete_membership_line',
                        args: [id],
                        }).then(function (rec) {
                ele.closest('tr').remove()
            });
        });

//        $(document).on("change", "#depend_partner", function (){
//            var member = document.getElementById("depend_partner").value;
//            console.log("NNNNNNNNNNN")
//            rpc.query({
//                    model:'membership.renewal',
//                    method: 'get_values_for_website',
//                    args: [member],
//                    }).then(function (result) {
//                        depend_member_no.value =result['membership_no'];
//                        dep_member_type.value =result['membership_category'];
//                });
//        });
        $(".add_extra_member").click(function (){
        var $new_row = $('.add_extra_project').clone(true);
        $new_row.removeClass('d-none');
        $new_row.removeClass('add_extra_project');
        $new_row.addClass('project_cost_line');
        $new_row.insertBefore($('.add_extra_project'));
        _.each($new_row.find('td'), function(val) {
            $(val).find('input').attr('required', 'required');
        });
    });

//        $(document).on('click', '.remove_line', function() {
//        console.log($(this).parent(),'PArenttt')
//        $(this).parent().parent().remove();
////        $('.total_cost').trigger('change');
//        });

//        $(document).on('click', '.edit_members', function(e){
//            console.log("LASTTT")
//            e.stopPropagation();
//            e.preventDefault();
//            var id = $(this).data('id');
//            $('#MemberRenewalEditModal').modal();
//            $('#MemberRenewalEditModal').find("h4[class='modal-title']").text("Update Academic Details")
//            var target = $(this).parents('#MemberRenewalEditModal'+id);
//            console.log(target,"LASTTT@@@@@@@@@@")
//
//            $('#MemberRenewalEditModal').find("select[id='depend_partner']").val($.trim($(this).closest("tr").find('td:eq(1)').text()))
//            $('#MemberRenewalEditModal').find("input[id='depend_member_no']").val($.trim($(this).closest("tr").find('td:eq(2)').text()))
//            $('#MemberRenewalEditModal').find("input[id='dep_new_member_no']").val($.trim($(this).closest("tr").find('td:eq(3)').text()))
//            $('#MemberRenewalEditModal').find("input[id='dep_age']").val($.trim($(this).closest("tr").find('td:eq(4)').text()))
//            $('#MemberRenewalEditModal').find("select[id='dep_member_type']").val($.trim($(this).closest("tr").find('td:eq(5)').text()))
//            $('#MemberRenewalEditModal').find("input[name='expiry_date']").val($.trim($(this).closest("tr").find('td:eq(6)').text()))
//           console.log("LASTTT11111111111")
//
//            });
        });
    });
// });


