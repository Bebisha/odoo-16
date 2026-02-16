from odoo import models, fields, api, _


class MRQtyAvailableWarning(models.TransientModel):
    _name = 'mr.quantity.available.warning'
    _description = 'Material Requisition Available Quantity Warning'

    name = fields.Char(string="Name")
    planning_id = fields.Many2one("production.planning", String="Planning Id")

    def process(self):
        for rec in self:
            if rec.planning_id and rec.planning_id.state == "new":
                rec.planning_id.state = "progress"
