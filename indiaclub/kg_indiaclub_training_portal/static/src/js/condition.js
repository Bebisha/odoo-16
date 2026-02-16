odoo.define('kg_indiaclub_training_portal.condition', function (require) {
    'use strict';

    var core = require('web.core');
    var rpc = require('web.rpc');
    var session = require('web.session');
    var ajax = require('web.ajax');
    var _t = core._t;

     $(document).ready(function() {
         $(document).on("change", "#input_fees_id", function (){
            var fees = document.getElementById("input_fees_id").value;
                rpc.query({
                     model  : 'kg.training.request.form',
                     method : 'get_training_amount_values',
                     args: [fees],
                }).then(function (result) {
                    document.getElementById('training_type').value = result['input_training_type'];
                    total_amount.value = result['total_amount'];
            });
         });

         $(document).on("change", "#input_slots", function() {
            var slot = document.getElementById("input_slots").value;
            var dt1 = document.getElementById("start_date").value;
            var dt2 = document.getElementById("end_date").value;

                  if(!(dt1 && dt2)){
                        alert('Fill The Start Date and End Date!')
                        document.getElementById("input_slots").value = "";
                  }

                  if(dt1 > dt2){
                        alert('Start Date must be less than End Date')
                        document.getElementById("input_slots").value = "";
                        document.getElementById("start_date_time").value = "";
                        document.getElementById("end_date_time").value = "";
                  }

                  if(dt1 < dt2){
                        rpc.query({
                            model: 'kg.training.request.form',
                            method: 'slot_website_get_datetime',
                            args: [slot,dt1,dt2],
                        }).then(function(result) {
                            start_date_time.value = result['slot_start_datetime'];
                            end_date_time.value = result['slot_end_datetime'];
                      });
                  }
         });

         $(document).on("click", "#start_date", function() {
             var slot = document.getElementById("input_slots").value;
             var dt1 = document.getElementById("start_date").value;
             var dt2 = document.getElementById("end_date").value;

             if(dt1 && dt2){
                document.getElementById("end_date").value = "";
                document.getElementById("input_slots").value = "";
                document.getElementById("start_date_time").value = "";
                document.getElementById("end_date_time").value = "";
             }
         });

         $(document).on("click", "#end_date", function() {
             var slot = document.getElementById("input_slots").value;
             var dt1 = document.getElementById("start_date").value;
             var dt2 = document.getElementById("end_date").value;

             if(dt1 && dt2){
                document.getElementById("start_date").value = "";
                document.getElementById("input_slots").value = "";
                document.getElementById("start_date_time").value = "";
                document.getElementById("end_date_time").value = "";
             }
         });


     });

});