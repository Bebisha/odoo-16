# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES


class TransportQuotation(models.Model):
    _name = 'transport.quotation'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'approval.mixin']
    _description = 'Transport Quotation'
    _order = 'sale_seq desc'
    _rec_name = 'sale_seq'

    partner_id = fields.Many2one('res.partner', string='Customer', help="Name of the Customer", required=True)
    email = fields.Char(string="Email", help="Email of the Customer", related='partner_id.email', readonly=False)
    phone = fields.Char(string="Phone", help="Phone of the Customer", related='partner_id.phone', readonly=False)
    street = fields.Char(string="Address", help="Address of the Customer", related='partner_id.street', readonly=False)
    sale_seq = fields.Char(string='Number', copy=False, readonly=True, index=True, default=lambda self: _('New'))
    state = fields.Selection(
        selection=[('draft', "Draft"), ('done', 'Done'), ('service_order', "Service Order"), ('cancel', "Cancelled")],
        string="State", help='Status of the Sale', readonly=True, copy=False, index=True, tracking=3, default='draft')
    type = fields.Selection(selection=[('project', 'Project')], string="Type")
    quotation_type_id = fields.Many2one('service.type', string="Type", required=True)
    company_id = fields.Many2one('res.company', string="Company", help='company', default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)
    date = fields.Date(string="Date", help="Date", default=fields.date.today())
    user_id = fields.Many2one('res.users', string='Sales Person', help='Sales Person of Quotation',
                              default=lambda self: self.env.user)
    line_ids = fields.One2many('transport.quotation.line', 'sale_id', string='Order Line')
    enquiry_sale = fields.Boolean(string='Enquiry Sale', default=False, copy=False)
    job_sale = fields.Boolean(string='Job Sale', default=False, copy=False)
    internal_note = fields.Html(string='Internal Note', help='Description related to the Quotation')
    amount_total = fields.Monetary(string='Amount Total', help='Total Amount to be paid', compute='_compute_total')
    amount_untaxed = fields.Monetary(string="Amount Untaxed", compute='_compute_total')
    enquiry_id = fields.Many2one('enquiry.transport', string='Enquiry')
    create_journey = fields.Boolean(string='HTI', default=False, copy=False)
    journey = fields.Many2one('journey.plan', string='Journey')
    mail_sent = fields.Boolean(string='Mail Sent', default=False, copy=False)
    truck_count = fields.Char('Truck Assigned', compute='get_truck_count')
    project_id = fields.Many2one('project.project', string="Project")
    project = fields.Boolean(string='Project', default=False, copy=False)
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    costing_sheet_line_ids = fields.One2many('costing.sheet.line', 'costing_sheet_line_id')
    amount_tax = fields.Monetary(string="Taxes", store=True, compute='_compute_total')
    discount_amount = fields.Monetary(string="Discount", store=True, compute='_compute_total')
    order_type = fields.Selection(selection=[('hti', 'HTI'), ('non_hti', 'Non HTI')])
    hti_create = fields.Boolean(string='HTI', default=False, copy=False)
    invoice_create = fields.Boolean(string='Invoice', default=False, copy=False)
    hti = fields.Many2one('hti.journey', string='HTI')
    move_id = fields.Many2one('account.move', string='Invoice Ref')
    enquiry_number = fields.Char('Enquiry')
    lpo_attachment = fields.Binary(string='LPO Attachment')
    lpo_date = fields.Date(string='LPO Date')
    lpo_reference = fields.Char(string='LPO Reference')
    contact_number = fields.Char(string='Contact Number')
    total_amount = fields.Float('Total Amount')
    contract_number = fields.Char('Contract Number')
    rfq_sequence = fields.Char("RFQ sequence")
    is_req_for_approval = fields.Boolean(copy=False, default=True)

    # branch_id = fields.Many2one('res.branch', string='Branch')

    def _get_branch_domain(self):
        """methode to get branch domain"""
        company = self.env.company
        branch_ids = self.env.user.branch_ids
        branch = branch_ids.filtered(
            lambda branch: branch.company_id == company)
        return [('id', 'in', branch.ids)]

    branch_id = fields.Many2one('res.branch', string='Branch', store=True,
                                readonly=False,
                                domain=_get_branch_domain)
    is_hti_bool = fields.Boolean(default=True, string="Is HTI")
    call_out_attachment = fields.Binary(string="Attachments")

    @api.depends('line_ids.sub_total', 'line_ids.price_reduce', 'line_ids.discount_amount')
    def _compute_total(self):
        """Compute the total amounts of the SO."""
        for order in self:
            order.amount_tax = 0
            order_lines = order.line_ids.filtered(lambda x: x.sale_id)
            order.amount_total = sum(order_lines.mapped('price_reduce'))
            order.amount_untaxed = sum(order_lines.mapped('sub_total'))
            for order_line in order_lines:
                for tax in order_line.tax_ids:
                    if tax.amount_type == 'fixed':
                        if tax.price_include:
                            sub_total = order_line.sub_total - tax.amount
                            order_line.sub_total = sub_total
                            order.amount_untaxed = order_line.sub_total
                            amount_tax = tax.amount
                            order.amount_tax += amount_tax
                        else:
                            amount_tax = tax.amount
                            order.amount_tax += amount_tax
                    elif tax.amount_type == 'percent':
                        if tax.price_include:
                            base_price = order_line.sub_total / (1 + (tax.amount / 100))
                            order_line.sub_total = base_price
                            order.amount_untaxed = order_line.sub_total
                            amount_tax = base_price * (tax.amount / 100)
                            order.amount_tax += amount_tax
                        else:
                            amount_tax = (order_line.sub_total * tax.amount) / 100
                            order.amount_tax += amount_tax
                    elif tax.amount_type == 'division':
                        if tax.price_include:
                            price = (order_line.price_unit * tax.amount) / 100
                            order_line.sub_total = order_line.price_unit - price
                            order.amount_untaxed = order_line.sub_total
                            amount_tax = (order_line.price_unit * tax.amount) / 100
                            order.amount_tax += amount_tax
                        else:
                            base_price = order_line.sub_total / (1 - (tax.amount / 100))
                            amount_tax = base_price * (tax.amount / 100)
                            order.amount_tax += amount_tax
            order.amount_total = order.amount_untaxed + order.amount_tax
            order.total_amount = order.amount_untaxed + order.amount_tax
            order.discount_amount = sum(order_lines.mapped('discount_amount'))

    @api.model_create_multi
    def create(self, vals_list):
        """Function for create sequence"""
        for vals in vals_list:
            if vals.get('sale_seq', 'New') == 'New':
                vals['sale_seq'] = self.env['ir.sequence'].next_by_code(
                    'quotation.sequence') or 'New'
                vals['rfq_sequence'] = vals['sale_seq']

        return super(TransportQuotation, self).create(vals_list)

    def action_done(self):
        """ Button Action for Confirm Button"""
        for order in self:
            if not order.line_ids:
                raise UserError(_("You cannot confirm without order lines"))
            if any(not line.tax_ids for line in order.line_ids):
                raise UserError(_("You are not able to confirm quotation without selecting tax in order lines"))
            if not order.is_done:
                raise UserError(_("Please Approve the quotation to proceed further"))
            order.state = 'done'
            analytic_pool = self.env['account.analytic.account']
            plan_id = self.env['account.analytic.plan'].search([('company_id', '=', order.company_id.id)], limit=1)
            if plan_id:
                analytic_val = {'name': order.contract_number, 'partner_id': order.partner_id.id, 'plan_id': plan_id.id}
            else:
                raise UserError("Analytic account plan is not Configured for the logged in User's Company")
            analytic = analytic_pool.search([('name', '=', order.contract_number)])
            if not analytic:
                analytic = analytic_pool.create(analytic_val)

            for line in order.line_ids:
                if not line.analytic_id:
                    line.analytic_id = analytic
            order.enquiry_id.quotation_status = order.state
            if order.state == 'done':
                order.enquiry_id.state = 'won'
                order.state = 'service_order'
                self.sale_seq = self.env['ir.sequence'].next_by_code('sale.sequence')

    def approve(self):
        res = super(TransportQuotation, self).approve()
        self = self.with_context(active_id=self.id, active_model=self._name)
        approval_vals = self.approvals_json
        if not approval_vals.get('next_approval'):
            self.action_done()
            self.approval_state = 'approve'
        return res

    # def show_projects(self):
    #     """ Redirect to Project """
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': 'Project',
    #         'view_mode': 'form',
    #         'res_model': 'project.project',
    #         'res_id': self.project_id.id,
    #     }

    def request(self):
        for rec in self:
            rec.is_req_for_approval = False
            rec.approval_state = 'request'

    def action_cancel(self):
        """ Button Action for Cancel Button"""
        self.state = 'cancel'
        enq = self.env['enquiry.transport'].search([('sale_id', '=', self.id)])
        enq.state = 'cancel'

    def action_reset(self):
        """ Button Action for Reset Button"""
        self.state = 'draft'
        self.is_req_for_approval = True
        self.is_done = True
        req = self.with_context(active_id=self.id, active_model=self._name)
        approval_vals = req.approval_id._get_initial_approval_structure()
        req._update_approval_state('draft', approval_vals)

    def action_email(self):
        """ Button Action for Reset to Send Mail Button"""
        mail_template = self.env.ref('kg_transport_logistics.sale_email_acknowledgment')
        if mail_template:
            mail_template.with_context(is_reminder=True).send_mail(
                self.id,
                force_send=True,
                raise_exception=False,
            )
        self.mail_sent = True

    def action_journey(self):
        """ Button action for Journey"""
        for rec in self:
            journey = self.env['journey.plan'].create({
                'partner_id': rec.partner_id.id,
                'sale_order_id': rec.id
            })
            rec.create_journey = True

            rec.journey = journey.id
            return {
                'type': 'ir.actions.act_window',
                'name': 'Journey',
                'view_mode': 'form',
                'res_model': 'journey.plan',
                'res_id': journey.id,
            }

    def show_journey(self):
        """ Button action for Journey"""
        return {
            'type': 'ir.actions.act_window',
            'name': 'Journey',
            'view_mode': 'form',
            'res_model': 'journey.plan',
            'res_id': self.journey.id,
        }

    def show_assigned_truck(self):
        """ Button action to view Truck Assigned"""
        fleet_id = self.env['fleet.vehicle'].search([('order_id', '=', self.id)])
        return {
            'type': 'ir.actions.act_window',
            'name': 'Truck Assigned',
            'view_mode': 'form',
            'res_model': 'fleet.vehicle',
            'res_id': fleet_id.id,
        }

    def get_truck_count(self):
        for rec in self:
            rec.truck_count = len(self.env['fleet.vehicle'].search(
                [('order_id', '=', self.id),
                 ('state_id', '=', self.env.ref('kg_transport_logistics.fleet_in_use').id)]))

    def action_assign(self):
        view_id = self.env.ref('kg_transport_logistics.truck_assign_wizard')
        if view_id:
            pay_wiz_data = {
                'name': _('Assign a Truck'),
                'type': 'ir.actions.act_window',
                'view_type': 'form',
                'view_mode': 'form',
                'res_model': 'truck.assign',
                'view_id': view_id.id,
                'target': 'new',
                'context': {
                    'default_name': self.sale_seq,
                    'default_order_id': self.id,
                },
            }
        return pay_wiz_data

    def import_xlsx_file(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Import File',
            'view_mode': 'form',
            'res_model': 'import.file',
            'target': 'new',
            'context': {'default_transport_quotation_id': self.id},
        }

    def action_create_hti(self):
        """ Button action for HTI"""
        for rec in self:
            hti = self.env['hti.journey'].create({
                'partner_id': rec.partner_id.id,
                'sale_name': rec.sale_seq,
                'transport_quotation_id': rec.id
            })
            for line in rec.line_ids:
                hti_line = self.env['indent.line'].create({
                    'hti_id': hti.id,
                    'product_id': line.product_id.id,
                    'qty': line.qty,
                    'uom_id': line.product_id.uom_id.id,
                    'price_unit': line.price_unit,
                    'discount': line.discount,
                    'sub_total': line.sub_total,
                    'tax_ids': line.tax_ids.ids,
                    'analytic_id': line.analytic_id.id

                })
            rec.hti_create = True
            rec.hti = hti.id
            return {
                'type': 'ir.actions.act_window',
                'name': 'HTI',
                'view_mode': 'form',
                'res_model': 'hti.journey',
                'res_id': hti.id,

            }

    def shows_hti(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'HTI',
            'view_mode': 'form',
            'res_model': 'hti.journey',
            'res_id': self.hti.id,

        }

    def action_create_invoice(self):
        """ Button action for Invoice"""
        for rec in self:
            enquiry = self.env['enquiry.transport'].search([('sale_id.journey.hti.id', '=', rec.id)])
            default_journal = self.env['account.journal'].search(
                [('type', '=', 'sale'), ('company_id', '=', self.company_id.id)], limit=1)
            if enquiry.type == 'rig or hoist':
                move = self.env['account.move'].create({
                    'move_type': 'out_invoice',
                    'invoice_date': rec.date,
                    'invoice_user_id': rec.user_id.id,
                    'journal_id': default_journal.id,
                    'payment_reference': rec.sale_seq,
                    'company_id': rec.company_id.id,
                    'invoice_origin': rec.sale_seq,
                    'partner_id': rec.partner_id.id,
                    'line_ids': [
                        (0, 0, {
                            'name': val.name,
                            'price_unit': val.price_unit,
                            'product_id': val.product_id.id,
                            'tax_ids': [(6, 0, val.tax_ids.ids)],
                            'quantity': val.qty

                        }) for val in rec.line_ids
                    ]
                })
                rec.invoice_create = True
                rec.move_id = move.id
                return {
                    'type': 'ir.actions.act_window',
                    'name': 'Invoices',
                    'view_mode': 'form',
                    'res_model': 'account.move',
                    'res_id': self.move_id.id,
                }
            else:
                move = self.env['account.move'].create({
                    'move_type': 'out_invoice',
                    'invoice_date': rec.date,
                    'invoice_user_id': rec.user_id.id,
                    'journal_id': default_journal.id,
                    'payment_reference': rec.sale_seq,
                    'company_id': rec.company_id.id,
                    'invoice_origin': rec.sale_seq,
                    'partner_id': rec.partner_id.id,
                    'line_ids': [
                        (0, 0, {
                            'name': val.name,
                            'price_unit': val.price_unit,
                            'product_id': val.product_id.id,
                            'quantity': val.qty,
                            'tax_ids': [(6, 0, val.tax_ids.ids)],
                        }) for val in rec.line_ids
                    ]
                })
                rec.invoice_create = True
                rec.move_id = move.id
        return {
            'type': 'ir.actions.act_window',
            'name': 'Invoices',
            'view_mode': 'form',
            'res_model': 'account.move',
            'res_id': self.move_id.id,
        }

    def shows_invoice(self):
        """ function for Invoice"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Invoices',
            'view_mode': 'form',
            'res_model': 'account.move',
            'res_id': self.move_id.id,
        }

    def create_invoice(self):
        """Creating invoice from service order when HTI boolean button is false"""
        for rec in self:
            default_journal = self.env['account.journal'].search(
                [('type', '=', 'sale'), ('company_id', '=', self.company_id.id)], limit=1)
            move = self.env['account.move'].create({
                'move_type': 'out_invoice',
                'invoice_date': rec.date,
                # 'invoice_user_id': rec.partner_id.id,
                'journal_id': default_journal.id,
                'payment_reference': rec.sale_seq,
                'company_id': rec.company_id.id,
                'invoice_origin': rec.sale_seq,
                'sale_hti': 'sale_document_no',
                'sale_document_no': rec.id,
                'partner_id': rec.partner_id.id,
                'line_ids': [
                    (0, 0, {
                        'name': val.name,
                        'price_unit': val.price_unit,
                        'product_id': val.product_id.id,
                        'quantity': val.qty,
                        'tax_ids': [(6, 0, val.tax_ids.ids)],
                    }) for val in rec.line_ids
                ]
            })

            return {
                'type': 'ir.actions.act_window',
                'name': 'Invoices',
                'view_mode': 'form',
                'res_model': 'account.move',
                'res_id': move.id,
            }


class QuotationLine(models.Model):
    _name = 'transport.quotation.line'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Quotation Line'

    product_id = fields.Many2one('product.product', string='Product', domain="[('detailed_type', '=', 'service')]")
    qty = fields.Float(string="Quantity", default='1.0')
    name = fields.Char(string="Description", related='product_id.default_code')
    price_unit = fields.Monetary(string="Unit Price", readonly=False)
    uom_id = fields.Many2one('uom.uom', string="Unit Of Measure", related='product_id.uom_id')
    sub_total = fields.Monetary(string="SubTotal", compute='_compute_amount_total')
    tax_ids = fields.Many2many(
        'account.tax',
        string="Taxes", readonly=False, domain="[('type_tax_use', '=', 'sale')]"
    )
    discount = fields.Float(
        string="Discount (%)",
        digits='Discount', )
    price_reduce = fields.Monetary(string='Price Reduce', compute='_compute_price_reduce')
    sale_id = fields.Many2one('transport.quotation', string="Quotation")
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)
    company_id = fields.Many2one('res.company', string="Company", help='company', default=lambda self: self.env.company)
    date = fields.Date(string="Date")
    discount_amount = fields.Float(compute="_compute_amount_total")
    analytic_id = fields.Many2one('account.analytic.account', string="Analytic Account")

    @api.depends('product_id', 'price_unit', 'qty', 'discount')
    def _compute_amount_total(self):
        for rec in self:
            rec.sub_total = False
            price_total = rec.qty * rec.price_unit
            discount_amount = 0
            rec.sub_total = price_total
            if price_total and rec.discount:
                discount_amount = price_total * (rec.discount / 100)
                rec.sub_total = price_total - discount_amount
            rec.discount_amount = discount_amount

    @api.onchange('product_id', 'qty')
    def onchange_price(self):
        self.price_unit = False
        for line in self:
            price = line.product_id.lst_price
            line.price_unit = price

    @api.onchange('product_id', )
    def onchange_tax(self):
        self.tax_ids = False
        for line in self:
            line.tax_ids = line.product_id.taxes_id

    @api.depends('price_unit', 'discount', 'tax_ids')
    def _compute_price_reduce(self):
        self.price_reduce = False
        tax_amount = 0
        for line in self:
            for tax in line.tax_ids:
                tax_amount += tax.amount
                line.price_reduce = line.sub_total + tax_amount


class CostingSheetLine(models.Model):
    _name = 'costing.sheet.line'

    costing_sheet_line_id = fields.Many2one('transport.quotation')
    distance_km = fields.Char('Distance Km')
    mark_up_percentage = fields.Char('Mark up Percentage')
    revenue_per_move_ro = fields.Float('Revenue per move RO')
    operating_expense_per_move_ro = fields.Float('Operating Expense per move RO')
    depreciation_per_move_ro = fields.Char('Depreciation per move RO')
    total_cost = fields.Float('Total Cost')
    net_profit_per_move_ro = fields.Float('Net Profit Per Move RO')
    profit_before_depreciation = fields.Float('Profit Before Depreciation')
    profit_before_depreciation_perc = fields.Float('Profit Before Depreciation %')
    net_profit_perc = fields.Float('Net Profit %')
    remarks = fields.Char('Remarks')
    camp_move_calculation = fields.Char('Camp Move Calculation')
