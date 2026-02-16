from odoo import fields, models, _, api
from odoo.exceptions import ValidationError


class CRMLead(models.Model):
    _inherit = 'crm.lead'

    lead_categories = fields.Selection([('inbound', 'Inbound'), ('existing', 'Existing'), ('new', 'New')])
    invoice_raised = fields.Boolean(string='Invoice Raised')
    invoice_number = fields.Char(string='Invoice Number')
    invoice_type = fields.Selection([('recurring', 'Recurring'), ('normal', 'Normal')])
    start_date = fields.Date(string='Start Date')
    end_date = fields.Date(string='End Date')
    attachment_ids = fields.Many2many('ir.attachment')
    invoice_detail_line_ids = fields.One2many('invoice.detail.line', 'lead_id')
    service_ids = fields.Many2many('crm.service', string="Services")
    sub_service_ids = fields.Many2many('crm.subservice', string="Sub Services")
    opportunity_type = fields.Selection([
        ('single', 'Single'),
        ('blanket', 'Blanket'),
        ('budgetary', 'Budgetary')], string='Opportunity Type',
        default='single', index=True,
        help="* Single: One-time job"
             "\n* Blanket: 1 or 2-year contract"
             "\n* Budgetary: Call of order or Open order where relevant invoice value input will be required")
    is_lost = fields.Boolean(default=False, string="Is Lost")
    is_restore = fields.Boolean(default=False, string="Is Restore")
    lost_before_stage_id = fields.Many2one("crm.stage", string="Lost Before Stage")
    actual_revenue = fields.Monetary('Actual Revenue', currency_field='company_currency', tracking=True)
    is_won_stage = fields.Boolean(related='stage_id.is_won', string="Is Won Stage", default=False)

    def button_action(self):
        self.invoice_raised = True

    def action_set_lost(self, **additional_values):
        """Override"""
        """ Lost semantic: probability = 0 or active = False """
        if additional_values:
            self.write(dict(additional_values))

    def toggle_active(self):
        res = super(CRMLead, self).toggle_active()
        self.is_restore = True
        self.is_lost = False
        self.active = True
        self.stage_id = self.lost_before_stage_id.id
        self.lost_before_stage_id = False
        return res

    @api.onchange('service_ids')
    def _get_sub_service(self):
        domain = []
        if self.service_ids:
            return {'domain': {'sub_service_ids': [('service_id', 'in', self.service_ids.ids)]}}
        else:
            return {'domain': {'sub_service_ids': [('service_id', 'in', [])]}}

    # def action_set_won_rainbowman(self):
    #     """when clicking the won button, a validation error occurs"""
    #     res = super(CRMLead, self).action_set_won_rainbowman()
    #     if not self.invoice_raised:
    #         raise ValidationError(_('Invoice would be raised \nPlease enter invoice number'))
    #     return res
    #
    # @api.onchange('stage_id')
    # def _onchange_stage(self):
    #     """when clicking the won stage, a validation error occurs"""
    #     if not self.invoice_raised:
    #         if self.stage_id.is_won:
    #             raise ValidationError(_('Invoice should be raised \nPlease enter invoice number'))


class InvoiceDetailLine(models.Model):
    _name = 'invoice.detail.line'

    lead_id = fields.Many2one('crm.lead')
    inv_no = fields.Char("Invoice No")
    salesperson_id = fields.Many2one('res.users', string="Salesperson")
    currency_id = fields.Many2one('res.currency', string="Currency",
                                  default=lambda self: self.env.user.company_id.currency_id)
    inv_date = fields.Date("Invoice Date")
    inv_amount = fields.Monetary("Amount")


class KGCRMLost(models.TransientModel):
    _inherit = 'crm.lead.lost'

    def action_lost_reason_apply(self):
        res = super(KGCRMLost, self).action_lost_reason_apply()
        lost_stage_id = self.env['crm.stage'].search([('is_lost', '=', True)], limit=1)
        leads = self.env['crm.lead'].browse(self.env.context.get('active_ids'))
        leads.write({
            'lost_before_stage_id': leads.stage_id.id,
            'stage_id': lost_stage_id.id,
            'is_lost': True
        })
        return res
