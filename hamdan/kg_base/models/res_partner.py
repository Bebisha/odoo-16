from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.osv import expression


class BusinessPartnerGroup(models.Model):
    _name = 'business.group'
    _description = "Business Group"

    name = fields.Char('Name')
    partner_id = fields.Many2one('res.partner', "Related Partner")
    email = fields.Char("Email")
    phone = fields.Char("Phone")
    is_walking_customer = fields.Boolean(default=False, string="Is walking customer")

    @api.constrains('is_walking_customer')
    def _check_is_walking_customer(self):
        """Function to ensure only one walking customer is exist"""
        for rec in self:
            count = rec.search_count([('is_walking_customer', '=', True)])
            if count > 1:
                raise ValidationError(_('Only one walking customer is allowed'))


class ResPartner(models.Model):
    _inherit = 'res.partner'

    prev_sys_id = fields.Char("Customer ID form Prev System")
    business_group_id = fields.Many2one('business.group', "Business Partner Group")
    internal_name = fields.Char("Internal Search")
    partner_code = fields.Char(string="Partner Code", copy=False, readonly=True, index=True,
                               default=lambda self: _('New'))
    user_id = fields.Many2one(
        'res.users', string='Salesperson',
        compute='_compute_user_id',
        company_dependent=True,
        precompute=True,  # avoid queries post-create
        readonly=False, store=True,
        help='The internal user in charge of this contact.')
    team_id = fields.Many2one(
        'crm.team', string='Sales Team',
        compute='_compute_team_id',
        company_dependent=True,
        precompute=True,  # avoid queries post-create
        ondelete='set null', readonly=False, store=True)

    @api.depends('parent_id')
    def _compute_team_id(self):
        for partner in self.filtered(lambda partner: not partner.team_id and partner.company_type == 'person' and partner.parent_id.team_id):
            partner.team_id = partner.parent_id.team_id

    @api.depends('parent_id')
    def _compute_user_id(self):
        """ Synchronize sales rep with parent if partner is a person """
        for partner in self.filtered(
                lambda partner: not partner.user_id and partner.company_type == 'person' and partner.parent_id.user_id):
            partner.user_id = partner.parent_id.user_id

    @api.model
    def create(self, vals):
        if vals.get('partner_code', _('New')) == _('New'):
            vals['partner_code'] = self.env['ir.sequence'].next_by_code('customer.vendor.code') or _('New')
        if vals.get('parent_id'):
            vals['partner_code'] = self.search([('id', '=', vals['parent_id'])]).partner_code
        return super(ResPartner, self).create(vals)

    @api.model
    def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
        args = list(args or [])
        if name:
            args += ['|', '|', ('name', operator, name), ('partner_code', operator, name), ('internal_name', operator, name)]
        return self._search(args, limit=limit, access_rights_uid=name_get_uid)

    @api.onchange('company_type')
    def onchange_company_type(self):
        if self.company_type == 'person' and not self.business_group_id:
            walking_customer = self.env['business.group'].search([('is_walking_customer', '=', True)], limit=1)
            self.business_group_id = walking_customer.id
        else:
            self.business_group_id = False

    @api.model
    def default_get(self, fields_list):
        res = super(ResPartner, self).default_get(fields_list)
        if res.get('company_type') == 'person':
            walking_customer = self.env['business.group'].search([('is_walking_customer', '=', True)], limit=1)
            res['business_group_id'] = walking_customer.id
        return res
