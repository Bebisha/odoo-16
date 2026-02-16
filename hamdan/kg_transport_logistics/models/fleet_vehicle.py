# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class FleetVehicle(models.Model):
    _inherit = 'fleet.vehicle'

    order_id = fields.Many2one('transport.quotation', 'Related SO', readonly=True)
    order_count = fields.Char('Truck Assigned', compute='get_order_count')
    ivms_vehicle_id = fields.Char('IVMS vehicle ID')
    site_id = fields.Many2one('vehicle.location', 'Site')
    first_trip_date = fields.Datetime('First Trip Date')
    last_trip_date = fields.Datetime('Last Trip Date')
    static_speed_limit = fields.Integer('Static Speed Limit')
    user_id = fields.Many2one('res.users', string="Driver")
    fault_vehicles_count = fields.Integer(compute='compute_fault_vehicle_count')
    material_issue_count = fields.Integer(compute='compute_material_issue_count')
    is_transport = fields.Boolean('Transport', related="company_id.transport")
    is_scrap = fields.Boolean("Recommended for scrap")
    attachment_expiry_date = fields.Date('Mulqia Expiry Date')
    is_scrap = fields.Boolean("Recommended for scrap")
    remarks = fields.Char("Remarks")
    rented_vehicle = fields.Boolean(string="Rented vehicle", default=False)
    partner_id = fields.Many2one('res.partner', string="Vendor")
    destination_location_id = fields.Many2one('stock.location', string="Destination Location")
    fleet_location_id = fields.Many2one('stock.location', string="Fleet location")
    mulqiya_no = fields.Char(string="Mulqiya NO")
    ivms_document = fields.Many2many('ir.attachment', 'ivms_document_rel' ,string="IVMS Document")
    opal_sticker =fields.Char(string="Opal sticker")

    def compute_fault_vehicle_count(self):
        for record in self:
            record.fault_vehicles_count = self.env['fault.fault'].search_count(
                [('vehicle_id', '=', self.id)])

    def compute_material_issue_count(self):
        for record in self:
            record.material_issue_count = self.env['stock.picking'].search_count(
                [('vehicle_id', '=', self.id)])

    def create_fleet_location(self):
        for rec in self:
            if not rec.fleet_location_id:
                params = self.env['ir.config_parameter'].sudo()
                virtual_location = params.get_param('virtual_location', default=False)
                fleet_location = self.env['stock.location'].create({
                    'name': '%s - %s' % (rec.model_id.name, rec.license_plate),
                    'location_id': virtual_location,
                    'usage': 'inventory',
                    'is_fleet': True
                })
                rec.fleet_location_id = fleet_location.id

    @api.model
    def create(self, vals_list):
        res = super(FleetVehicle, self).create(vals_list)
        res.create_fleet_location()
        return res

    def fault_vehicles(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Vehicles',
            'view_mode': 'tree,form',
            'res_model': 'fault.fault',
            'domain': [('vehicle_id', '=', self.id)],
            'context': "{'create': False}"
        }

    def material_issue(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Material Issue',
            'view_mode': 'tree,form',
            'res_model': 'stock.picking',
            'domain': [('vehicle_id', '=', self.id)],
            'context': "{'create': False}"
        }

    def action_view_quotation(self):
        """ Button action to view Truck Assigned"""
        return {
            'type': 'ir.actions.act_window',
            'name': 'Transport Quotation',
            'view_mode': 'form',
            'res_model': 'transport.quotation',
            'res_id': self.order_id.id,
        }

    def get_order_count(self):
        for rec in self:
            rec.order_count = len(rec.order_id)

    @api.model
    def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
        args = list(args or [])
        if name:
            args += ['|', ('name', operator, name), ('license_plate', operator, name)]
        return self._search(args, limit=limit, access_rights_uid=name_get_uid)


class FleetVehicleModel(models.Model):
    _inherit = 'fleet.vehicle.model'

    vehicle_type = fields.Selection(selection_add=[('truck', 'Truck')], ondelete={'truck': 'cascade'})


class FleetVehicleState(models.Model):
    _inherit = 'fleet.vehicle.state'

    is_available = fields.Boolean(string="Is Available")
    is_inuse = fields.Boolean(string="Is Inuse")
    is_vor = fields.Boolean(string="Is Vor")


class StockLocation(models.Model):
    _inherit = 'stock.location'

    is_fleet = fields.Boolean(default=False)


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    virtual_location = fields.Many2one('stock.location', 'Fleet Location')

    @api.model
    def get_values(self):
        res = super(ResConfigSettings, self).get_values()
        params = self.env['ir.config_parameter'].sudo()
        virtual_location = params.get_param('virtual_location', default=False)
        res.update(
            virtual_location=int(virtual_location)
        )
        return res

    def set_values(self):
        super(ResConfigSettings, self).set_values()
        self.env['ir.config_parameter'].sudo().set_param("virtual_location", self.virtual_location.id)
