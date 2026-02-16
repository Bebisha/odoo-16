from odoo import fields, models, api


class VehicleCharge(models.Model):
    _name = "vehicle.charge"
    _description = "Travel management Vehicle details under Vehicle Charge pages"

    name = fields.Char(string='Title',required=True)
    quantity = fields.Integer(string='Quantity',default=1)
    unit = fields.Integer(string='Unit')
    amount = fields.Float(string='Amount')
    vehicle_types_id = fields.Many2one('configuration.vehicle', string="Vehicle Type id")
    service_id = fields.Many2one('service.types', string="Service Types")
    estimated_id = fields.Many2one('tour.package', string="Estimated")
    subtotal = fields.Float(string='Subtotal', compute="_compute_subtotal")

    @api.depends('quantity', 'amount')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.amount

