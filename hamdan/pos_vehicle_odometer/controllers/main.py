# -*- coding: utf-8 -*-
import json
from odoo import http
from odoo.http import request
from datetime import date


class PosVehicleCreation(http.Controller):
    @http.route('/create_vehicle_data', type="json", auth="user")
    def create_vehicle_data(self, vehicle_name, vehicle_odometer, customer, vehicle_number, **kwargs):
        partner_id = request.env['res.partner'].search([('id', '=', customer)])
        vehicle_id = request.env['partner.vehicle'].search(
            [('vehicle_num', '=', vehicle_number), ('partner_id', '=', partner_id.id)])
        if not vehicle_id:
            vehicle_id = request.env['partner.vehicle'].create({
                'name': vehicle_name,
                'vehicle_num': vehicle_number,
                'partner_id': partner_id.id
            })
        partner_id.write({'partner_vehicle_ids': [(0, 0, {
            'name': vehicle_name,
            'partner_id': partner_id.id,
            'vehicle_id': vehicle_id.id,
            'vehicle_num': vehicle_id.vehicle_num,
            'odo_meter_val': vehicle_odometer,
            'date': date.today(),
        })]})
