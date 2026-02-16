# -*- coding: utf-8 -*-

from odoo import fields, models, api, _
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import AccessDenied, UserError


class EmployeeAssets(models.Model):
    _name = 'hr.employee.assets'
    _description = 'Employee Assets'
    _rec_name = 'name'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char(default='New', string='Code', copy=False, help="Code")
    company_id = fields.Many2one('res.company', 'Company', readonly=True, help="Company",
                                 default=lambda self: self.env.user.company_id)
    date_request = fields.Date(string='Requested Date', required=True, readonly=True,
                               help="Requested date",
                               states={'draft': [('readonly', False)]}, default=fields.Date.today())
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True, help="Employee",
                                  default=lambda self: self.env.user.employee_id.id,
                                  states={'draft': [('readonly', False)]})
    employee_designation_id = fields.Many2one('hr.job', string='Position Title', related='employee_id.job_id')
    employee_manager_id = fields.Many2one('hr.employee', 'Employee Manager', related='employee_id.parent_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    notes = fields.Html(string='Notes')
    location_id = fields.Many2one('stock.location', string='Location', domain=[('is_it_loc', '=', True)], required=True)
    state = fields.Selection([('draft', 'Draft'),
                              ('approved', 'Approved'),
                              ('returned', 'Returned'),
                              ('rejected', 'Refused')], string='Status', default='draft',
                             )

    asset_ids = fields.One2many('hr.assets.products', 'employee_asset_id', string='Assets')
    return_date = fields.Date(string="Return Date")
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)

    employee_asset_id = fields.Many2one('hr.clearance')

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('hr.employee.assets')
        return super(EmployeeAssets, self).create(vals_list)

    def request_assets(self):
        """ Request Assets for each employee"""
        for rec in self.asset_ids:
            if self.is_done == False:
                raise UserError(_("Please get the request Approved before Confirmation"))
            self.state = 'approved'
            product = self.env['stock.quant'].search(
                [('product_id', '=', rec.product_id.id),
                 ('location_id', '=', self.location_id.id)])
            product.quantity = rec.product_id.qty_available - rec.quantity

    def cancel_assets(self):
        """ cancel assets for each employee"""
        for rec in self:
            rec.state = 'cancel'

    def return_assets(self):
        """ Return employee Assets"""
        self.return_date = fields.Date.today()
        self.state = 'returned'
        for rec in self.asset_ids:
            product = self.env['stock.quant'].search(
                [('product_id', '=', rec.product_id.id),
                 ('location_id', '=', self.location_id.id)])
            product.quantity = rec.product_id.qty_available + rec.quantity


class EmployeeAssetProducts(models.Model):
    _name = 'hr.assets.products'
    _description = 'Hr Assets Products'

    product_id = fields.Many2one('product.product', string='Product', help="Product")
    product_ids = fields.Many2many('product.product', compute="_compute_product_ids")
    description = fields.Char(string="Description", related='product_id.name')
    employee_asset_id = fields.Many2one('hr.employee.assets', string='Employee Asset')
    location_id = fields.Many2one('stock.location', string="Location", compute='_compute_location_id')
    quantity = fields.Float(string='Quantity', default=1.0)

    @api.depends('employee_asset_id.location_id')
    def _compute_location_id(self):
        for rec in self:
            rec.location_id = rec.employee_asset_id.location_id

    @api.depends('location_id')
    def _compute_product_ids(self):
        """ Dynamic domain for product_idw"""
        self.product_ids = False
        for rec in self:
            if rec.location_id:
                rec.product_ids = rec.location_id.quant_ids.mapped('product_id')
