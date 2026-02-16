from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES


class DamageSettlement(models.Model):
    _name = 'hr.assets.damage'
    _description = 'Assets Damage Settlement'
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
    state = fields.Selection([('draft', 'Draft'),
                              ('approve', 'Approve'),
                              ('settled', 'Settled'),
                              ('cancel', 'Cancel'),
                              ], string='Status', default='draft',
                             )
    damaged_product_ids = fields.One2many('hr.damage.products', 'employee_damage_id', string='Assets')
    hamdan_it_scrap_location_id = fields.Many2one('stock.location', string='Hamdan IT Scrap',
                                                  domain=[('is_it_scrap_loc', '=', True)])
    explanation_by_employee = fields.Text(string="Explanation of the Damage")
    cost_for_damage = fields.Float(string="Cost For Damage")
    settlement_type = fields.Selection([
        ('salary', 'Salary'),
        ('resignation', 'At the time of Resignation'),
        ('pf', 'PF'),
        ('no_settlement', 'No Settlement')
    ], string="Settlement Type")
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('hr.employee.damage.assets')
        return super(DamageSettlement, self).create(vals_list)

    def request_assets_damage(self):
        """ Request Assets for each employee"""
        for rec in self:
            if rec.is_done == False:
                raise ValidationError(_("Please get the request Approved before Confirmation"))
            rec.state = 'approve'

    def cancel_assets_damage(self):
        """ cancel assets for each employee"""
        for rec in self:
            rec.state = 'cancel'

    def request_settlement(self):
        for rec in self.damaged_product_ids:
            quant = self.env['stock.quant'].search(
                [('product_id', '=', rec.product_id.id),
                 ])
            quant.write({
                'location_id': self.hamdan_it_scrap_location_id,
                'quantity': rec.quantity,
            })
        self.state = 'settled'


class EmployeeDamageProducts(models.Model):
    _name = 'hr.damage.products'
    _description = 'Hr Damage Products'

    product_id = fields.Many2one('product.product', string='Product', help="Product")
    product_ids = fields.Many2many('product.product', compute="_compute_product_ids")
    description = fields.Char(string="Description", related='product_id.name')
    employee_damage_id = fields.Many2one('hr.assets.damage', string='Employee Damage')
    quantity = fields.Float(string='Quantity', default=1.0)

    @api.depends('employee_damage_id.employee_id')
    def _compute_product_ids(self):
        """ Dynamic domain for product_idw"""
        self.product_ids = False
        for rec in self:
            asset_obj = self.env['hr.employee.assets'].search(
                [('employee_id', '=', rec.employee_damage_id.employee_id.id)])
            rec.product_ids = asset_obj.asset_ids.mapped('product_id')
