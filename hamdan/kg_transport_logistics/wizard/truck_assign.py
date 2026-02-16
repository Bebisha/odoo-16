# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class TruckAssignWizard(models.TransientModel):
    _name = 'truck.assign'
    _description = "Truck Assign"

    name = fields.Char('Order', readonly=True)
    in_use_truck_ids = fields.Many2many('fleet.vehicle', 'In use trucks', compute='_compute_in_use_trucks')
    truck_id = fields.Many2one('fleet.vehicle', "Truck", domain="[('id', 'in', in_use_truck_ids)]")
    date = fields.Date(string="Date", default=fields.Date.today)
    order_id = fields.Many2one('transport.quotation', 'Order')

    @api.depends('truck_id')
    def _compute_in_use_trucks(self):
        for rec in self:
            rec.in_use_truck_ids = self.env['fleet.vehicle'].search(
                [('state_id', '=', self.env.ref('kg_transport_logistics.fleet_available').id),
                 ('company_id', '=', self.order_id.company_id.id)])

    def assign_truck(self):
        for rec in self:
            rec.truck_id.state_id = self.env.ref('kg_transport_logistics.fleet_in_use').id
            rec.truck_id.order_id = rec.order_id.id
