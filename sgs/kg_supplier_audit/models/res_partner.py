from odoo import api, fields, models, _
import uuid


class ResPartner(models.Model):
    _inherit = 'res.partner'

    is_audit_supplier = fields.Boolean('Audit Supplier')
    is_audit_customer = fields.Boolean('Audit Customer')
    show_graph = fields.Boolean('Show Summary Graph')
    audit_cust_line_ids = fields.One2many('audit.cust.line', 'supplier_id')
    access_token = fields.Char('Security Token', copy=False, compute="_portal_ensure_token", store=True)

    @api.constrains('is_audit_supplier', 'is_audit_customer')
    @api.depends('access_token')
    def _portal_ensure_token(self):
        """ Get the current record access token """
        for rec in self:
            if not rec.access_token:
                rec.sudo().write({'access_token': str(uuid.uuid4())})
            else:
                rec.access_token = rec.access_token

    # com_audit_customer = fields.Boolean(compute="_compute_audit_customer")
    #
    # @api.depends('audit_cust_line_ids')
    # def _compute_audit_customer(self):
    #     for rec in self:
    #         lines = self.env['audit.cust.line'].search([('partner_id', '=', self.id)])
    #         if lines:
    #             rec.is_audit_customer = True
    #         else:
    #             rec.is_audit_customer = False
    #         rec.com_audit_customer = True


class AuditCustLine(models.Model):
    _name = 'audit.cust.line'

    supplier_id = fields.Many2one('res.partner', string="Supplier")
    partner_id = fields.Many2one('res.partner', string="Customer", domain="[('is_audit_supplier', '=', True)]")
    email = fields.Char(related='partner_id.email')
    phone = fields.Char(related='partner_id.phone')


