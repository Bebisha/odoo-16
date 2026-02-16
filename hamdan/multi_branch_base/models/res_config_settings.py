from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    branch_operation_type_id = fields.Many2one('stock.picking.type', string='Operation Type',
                                               related="company_id.branch_operation_type_id", readonly=False,
                                               domain="[('code', '=', 'internal'), ('company_id', '=', company_id)]")
    branch_transit_location_id = fields.Many2one('stock.location', string='Branch Transit Location',
                                                 related="company_id.branch_transit_location_id", readonly=False,
                                                 domain="[('usage', '=', 'transit'), ('company_id', '=', company_id)]")

    # @api.model
    # def get_values(self):
    #     res = super(ResConfigSettings, self).get_values()
    #     params = self.env['ir.config_parameter'].sudo()
    #     branch_operation_type_id = params.get_param('branch_operation_type_id', default=False)
    #     branch_transit_location_id = params.get_param('branch_transit_location_id', default=False)
    #
    #     res.update(
    #         branch_operation_type_id=int(branch_operation_type_id),
    #         branch_transit_location_id=int(branch_transit_location_id),
    #     )
    #     return res
    #
    # def set_values(self):
    #     super(ResConfigSettings, self).set_values()
    #     self.env['ir.config_parameter'].sudo().set_param("branch_operation_type_id", self.branch_operation_type_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("branch_transit_location_id",
    #                                                      self.branch_transit_location_id.id


class ResCompany(models.Model):
    _inherit = 'res.company'

    branch_operation_type_id = fields.Many2one('stock.picking.type', string='Operation Type',
                                               domain="[('code', '=', 'internal'), ('company_id', '=', company_id)]")
    branch_transit_location_id = fields.Many2one('stock.location', string='Branch Transit Location',
                                                 domain="[('usage', '=', 'transit'), ('company_id', '=', company_id)]")
