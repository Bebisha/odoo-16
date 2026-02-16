# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import AccessDenied, UserError


class UpdateDiscount(models.Model):
    _name = 'update.discount'
    _description = 'Update Discount'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char("Name", default='New')
    company_id = fields.Many2one('res.company', string="Company")
    date = fields.Date(string="Requesting Date", default=fields.Date.today())
    previous_discount_limit = fields.Float(string='Previous Discount Limit')
    # requesting_discount_limit = fields.Float(string='Requesting Discount Limit')
    sale_id = fields.Many2one('sale.order', string="Order")
    state = fields.Selection(
        selection=[('draft', 'Draft'), ('done', 'Done'), ('rejected', 'Rejected')], string='Status', required=True,
        readonly=True, tracking=True, default='draft')
    note = fields.Html(string="Notes")
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    discount_ids = fields.One2many('update.discount.line', 'line_id',store=True)
    is_req_for_approval = fields.Boolean(copy=False, default=True)

    @api.onchange('sale_id')
    def onchange_sale(self):
        if self.sale_id:
            self.previous_discount_limit = self.sale_id.requested_discount_limit
        else:
            self.previous_discount_limit = self.env['ir.config_parameter'].sudo().get_param('kg_dunlop.discount_limit')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'update.discount') or _('New')
        return super(UpdateDiscount, self).create(vals_list)

    def action_confirm(self):
        """ confirm function for update Discount"""
        if not self.is_done:
            raise UserError(_("Please get the Discount Approved before Confirmation"))
        for rec in self.discount_ids:
            rec.sale_line_id.discount = rec.requesting_discount
        self.state = 'done'

    def request(self):
        for rec in self:
            rec.is_req_for_approval = False
            rec.approval_state = 'request'


class UpdateDiscountLine(models.Model):
    _name = 'update.discount.line'
    _description = 'Update Discount Line'

    line_id = fields.Many2one('update.discount')
    product_id = fields.Many2one('product.template', required=True)
    requesting_discount = fields.Float('Requesting Discount', required=True)
    sale_line_id = fields.Many2one('sale.order.line')
