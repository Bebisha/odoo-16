from odoo import fields, models, api
from datetime import datetime


class AssetMaster(models.Model):
    _name = 'asset.master'
    _description = 'Asset Master'
    _inherit = ['mail.thread']

    _sql_constraints = [
        ('unique_code', 'unique (code)',
         'Asset Code unique for each Asset.')
    ]

    name = fields.Char(string="Name", copy=False, tracking=True)
    code = fields.Char(string="Asset ID", copy=False, tracking=True,readonly=True)
    active = fields.Boolean(default=True, copy=False)
    is_consume = fields.Boolean(default=False, copy=False, string="Is consumed?")
    history_ids = fields.One2many('asset.history', 'asset_id', string="Asset History")
    asset_account_id = fields.Many2one('account.asset', string="Asset Account", copy=False)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'active')], default='draft', string="State")
    is_allocated = fields.Boolean(default=False, copy=False, readonly=True, store=True)
    is_active = fields.Boolean(string="Active", default=True)
    asset_category_id = fields.Many2one('asset.category', string='Asset Category')

    def name_get(self):
        result =[]
        for record in self:
            result.append((record.id,record.name+"["+str(record.code)+']'))
        return result

    @api.model
    def create(self,vals):
        vals['code'] = self.env['ir.sequence'].next_by_code('asset.master')+"-"+str(datetime.today().strftime('%y-%m-%d'))
        return super(AssetMaster, self).create(vals)

    def open_history(self):
        return{
            'name': 'Asset History',
            'view_mode': 'tree,form',
            'view_id': False,
            'res_model': 'asset.history',
            'context': {'search_default_asset_id': self.id},
            'domain': [('id', 'in', self.history_ids.ids)],
            'type': 'ir.actions.act_window',
        }
