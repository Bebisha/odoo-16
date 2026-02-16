from odoo import api, fields, models, _


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    hr = fields.Many2one('hr.employee', string="HR", required=True)
    finance = fields.Many2one('hr.employee', string="Finance", required=True)
    ceo = fields.Many2one('hr.employee', string="CEO", required=True)

    def set_values(self):
        res = super(ResConfigSettings, self).set_values()
        self.env['ir.config_parameter'].sudo().set_param('kg_hr.hr', self.hr.id)
        self.env['ir.config_parameter'].sudo().set_param('kg_hr.finance', self.finance.id)
        self.env['ir.config_parameter'].sudo().set_param('kg_hr.ceo', self.ceo.id)
        return res

    @api.model
    def get_values(self):
        res = super(ResConfigSettings, self).get_values()
        ICPSudo = self.env['ir.config_parameter'].sudo()
        res.update(
            hr=int(ICPSudo.get_param('kg_hr.hr')),
            finance=int(ICPSudo.get_param('kg_hr.finance')),
            ceo=int(ICPSudo.get_param('kg_hr.ceo')),
        )
        return res
