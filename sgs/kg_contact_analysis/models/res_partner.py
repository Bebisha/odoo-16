from odoo import fields, models, api, _
from odoo.exceptions import UserError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    sales_teams_ids = fields.Many2many('crm.team', string='Sales Team')
    kg_user_ids = fields.Many2many('res.users', string='SalesPerson', default=lambda self: [(4, self.env.user.id)])
    # user_ids = fields.Many2many('res.users', string='SalesPerson', default=lambda self: [(4, self.env.user.id)])
    name = fields.Char(index=True, default_export_compatible=True, default=lambda self: _('New'))
    user_id = fields.Many2one(
        'res.users', string='Salesperson',
        compute='_compute_user_id',
        precompute=True,  # avoid queries post-create
        readonly=False, store=True,
        help='The internal user in charge of this contact.')

    @api.depends('parent_id')
    def _compute_user_id(self):
        """ Synchronize sales rep with parent if partner is a person """
        for partner in self.filtered(
                lambda partner: not partner.user_id and partner.company_type == 'person' and partner.parent_id.user_id):
            partner.user_id = partner.parent_id.user_id

    @api.model
    def create(self, values):
        if not values['name'] == 'NEW':
            if 'name' in values:
                exis_data_id = self.search([('name', '=', values['name'])])
                if exis_data_id:
                    raise UserError(
                        _('Contact with same name already exist, kindly search the contact list before create!'))

        return super(ResPartner, self).create(values)

    @api.onchange('name')
    def set_caps(self):
        val = str(self.name)
        self.name = val.upper()
