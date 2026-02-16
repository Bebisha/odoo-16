from odoo import models, fields, api, _


class BrandCode(models.Model):
    _name = 'brand.code'
    _rec_name = "code"



    name = fields.Char(string='Type Name', required=True)
    color = fields.Integer(string='Color')
    code = fields.Char(string="Brand Code", copy=False, index=True, readonly=False,default=lambda self: _('New'))

    @api.model
    def create(self, vals):
        if vals.get('code', _('New')) == _('New'):
            vals['code'] = self.env['ir.sequence'].next_by_code(
                'brand_code_seq') or _('New')
        res = super(BrandCode, self).create(vals)
        return res