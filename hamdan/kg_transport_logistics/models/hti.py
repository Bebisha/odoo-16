# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class HTI(models.Model):
    _name = 'hti.journey'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'HTI'
    _rec_name = 'hti_seq'

    partner_id = fields.Many2one('res.partner', string='Customer', help="Name of the Customer")
    email = fields.Char(string="Email", help="Email of the Customer", related='partner_id.email', readonly=False)
    phone = fields.Char(string="Phone", help="Phone of the Customer", related='partner_id.phone', readonly=False)
    street = fields.Char(string="Address", help="Address of the Customer", related='partner_id.street', readonly=False)
    date = fields.Date(string="Date", help="Date Promised", default=fields.date.today())
    enq_date = fields.Date(string="Customer Enquiry Date")
    partner_location_id = fields.Many2one('stock.location', string='Partner Location')
    # location_id = fields.Many2one('res.country.state', string='Place of Departure', help='From Location')
    # location_dest_id = fields.Many2one('res.country.state', string='Place of Arrival')
    arrival_place = fields.Many2one('journey.location', string='Place of Departure')
    departure_place = fields.Many2one('journey.location', string='Place of Arrival')
    current_location_id = fields.Many2one('res.country.state', string="Place of Report", help='To Location')
    stop_location_id = fields.Many2one('res.country.state', string="Stops (if any)")
    doc_no = fields.Char(string='Document No', help='No of the Document ')
    doc_type = fields.Many2one('ir.attachment', string="Target Document Type", help='Type of the document')
    company_id = fields.Many2one('res.company', string="Organization", help='company',
                                 default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)
    business_partner_id = fields.Many2one('res.partner', string='Business Partner')

    user_id = fields.Many2one('res.users', string='Sales person', help='Sales Person of HTI',
                              default=lambda self: self.env.user)
    hti_seq = fields.Char(string='Number', copy=False,
                          readonly=False,
                          index=True, default=lambda self: _('New'))
    description = fields.Text(string="Description")
    warehouse_id = fields.Many2one('stock.warehouse', string='Warehouse')
    indent_line_ids = fields.One2many('indent.line', 'hti_id', string="Indent Line")
    timesheet_line_ids = fields.One2many('timesheet.line', 'hti_id', string="Indent Line")
    price_list_id = fields.Many2one('product.pricelist', string='Pricelist')
    activity = fields.Char(string="Activity")
    job_activity = fields.Char(string="Job Activity")
    total_lines = fields.Float(string="Total Lines")
    tax_amount = fields.Float(string="Tax Amount")
    grand_total = fields.Monetary(string="Grand Total", compute='_compute_total',
                                  store=True)

    sale_name = fields.Char('Order Name')
    transport_quotation_id = fields.Many2one('transport.quotation', string="Service Order")
    enquiry_id = fields.Many2one('enquiry.transport')
    remarks = fields.Char('Remarks')
    untaxed_total = fields.Monetary("Untaxed Total", compute="compute_total")
    tax_total = fields.Monetary("Tax Amount", compute="compute_total")
    amount_total = fields.Monetary("Total", compute="compute_total")
    contract_number = fields.Char('Contract Number', related='transport_quotation_id.contract_number')
    hti_attachment = fields.Binary(string="Attachments")

    @api.depends('indent_line_ids', 'indent_line_ids.sub_total')
    def compute_total(self):
        for rec in self:
            rec.untaxed_total = sum(rec.indent_line_ids.mapped('untaxed_total'))
            rec.tax_total = sum(rec.indent_line_ids.mapped('amount_tax'))
            rec.amount_total = sum(rec.indent_line_ids.mapped('sub_total'))

    @api.constrains('indent_line_ids')
    def check_tax_line(self):
        if any(not line.tax_ids for line in self.indent_line_ids):
            raise UserError(_("You are not able to confirm quotation without selecting tax in Indent lines"))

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

    state = fields.Selection(
        selection=[
            ('draft', "Draft"),
            ('done', 'Done'),
            ('invoice', "Invoiced"),
            ('cancel', "Cancelled"),
        ],
        string="State", help='Status of the HTI',
        readonly=True, copy=False, index=True,
        tracking=3,
        default='draft')
    move_id = fields.Many2one('account.move', string='Invoice Ref')

    @api.onchange('transport_quotation_id')
    def _onchange_transport_quotation_id(self):
        """Adding the Indent line based on the Service Order."""
        for res in self.transport_quotation_id.line_ids:
            indent_line_data = {
                'product_id': res.product_id.id,
                'name': res.name,
                'qty': res.qty,
                'price_unit': res.price_unit,
                'tax_ids': [(6, 0, res.tax_ids.ids)],
                'sub_total': res.sub_total
            }
            indent_line = self.env['indent.line'].create(indent_line_data)
            self.write({'indent_line_ids': [(6, 0, indent_line.ids)], })

    @api.depends('indent_line_ids.sub_total')
    def _compute_total(self):
        """Compute the total amounts of the Indent line."""
        for order in self:
            order_lines = order.indent_line_ids.filtered(lambda x: x.hti_id)
            order.grand_total = sum(order_lines.mapped('sub_total'))

    @api.model_create_multi
    def create(self, vals_list):
        """Function for create sequence"""
        for vals in vals_list:
            if vals.get('hti_seq', 'New') == 'New':
                vals['hti_seq'] = self.env['ir.sequence'].next_by_code(
                    'hti.sequence') or 'New'
        return super(HTI, self).create(vals_list)

    def action_done(self):
        """ Button Action for Confirm Button"""
        if any(not line.tax_ids for line in self.indent_line_ids):
            raise UserError(_("You are not able to confirm quotation without selecting tax in order lines"))
        self.state = 'done'

    def action_cancel(self):
        """ Button Action for Cancel Button"""
        self.state = 'cancel'
        self.move_id.state = 'cancel'
        # enq = self.env['enquiry.transport'].search([('sale_id.journey.hti', '=', self.id)])
        # enq.sale_id.state = 'cancel'
        # enq.sale_id.journey.state = 'cancel'
        # enq.state = 'cancel'

    def action_reset(self):
        """ Button Action for Reset to Draft Button"""
        self.state = 'draft'
        self.move_id.unlink()

    def show_service(self):
        """ Redirects to Service Request"""
        quotation = self.env['enquiry.transport'].search([('sale_id.journey.hti', '=', self.id)])
        return {
            'type': 'ir.actions.act_window',
            'name': 'Service Request',
            'view_mode': 'tree,form',
            'res_model': 'service.job',
            'domain': [('enq_id', '=', quotation.id)],
        }

    def show_trip(self):
        """ Redirects to Trip details of HTI"""
        trip = self.env['journey.plan'].search([('hti', '=', self.id)])
        return {
            'type': 'ir.actions.act_window',
            'name': 'Trip',
            'view_mode': 'tree,form',
            'res_model': 'journey.plan',
            'domain': [('id', '=', trip.id)],
        }

    def action_invoice(self):
        for rec in self:
            default_journal = self.env['account.journal'].search(
                [('type', '=', 'sale'), ('company_id', '=', self.company_id.id)], limit=1)
            move = self.env['account.move'].create({
                'move_type': 'out_invoice',
                'invoice_date': rec.date,
                'invoice_user_id': rec.user_id.id,
                'journal_id': default_journal.id,
                'payment_reference': rec.hti_seq,
                'company_id': rec.company_id.id,
                'invoice_origin': rec.hti_seq,
                'contract_number': rec.contract_number,
                'sale_hti': 'hti_document_no',
                'hti_document_no': rec.id,
                'partner_id': rec.partner_id.id,
                'desc': rec.description,
                'invoice_line_ids': [
                    (0, 0, {
                        'name': val.name,
                        'price_unit': val.price_unit,
                        'product_id': val.product_id.id,
                        'discount': val.discount,
                        'analytic_distribution':  {val.analytic_id.id: 100},
                        'tax_ids': [(6, 0, val.tax_ids.ids)],
                        'quantity': val.qty

                    }) for val in rec.indent_line_ids
                ]
            })
            rec.state = 'invoice'
            rec.move_id = move.id
            return {
                'type': 'ir.actions.act_window',
                'name': 'Invoices',
                'view_mode': 'form',
                'res_model': 'account.move',
                'res_id': self.move_id.id,
            }

    def show_invoice(self):
        """ function for Invoice"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Invoices',
            'view_mode': 'form',
            'res_model': 'account.move',
            'res_id': self.move_id.id,
        }


class TimesheetLines(models.Model):
    _name = 'timesheet.line'

    hti_id = fields.Many2one('hti.journey', string='Hti')
    employee_id = fields.Many2one('hr.employee', string="Employee", domain="[('company_id','=',company_id)]")
    description = fields.Char("Description")
    hours = fields.Float("Time Taken(In Hours)")
    company_id = fields.Many2one('res.company', "Company", related='hti_id.company_id')


class IndentLine(models.Model):
    _name = 'indent.line'

    sequence = fields.Integer(default=10)
    hti_id = fields.Many2one('hti.journey', string='Hti')
    product_id = fields.Many2one('product.product', string='Product', required=True, domain="[('detailed_type', '=', 'service')]")
    qty = fields.Float(string="Quantity", default='1.0')
    name = fields.Char(string="Description", related='product_id.default_code')
    price_unit = fields.Float(string="Unit Price")
    sub_total = fields.Monetary(string="Total")
    tax_ids = fields.Many2many('account.tax', string="Taxes", readonly=False, domain=[('type_tax_use', '=', 'sale')])
    amount_tax = fields.Float(string="Amount Tax")
    list_price = fields.Monetary(string="List price", readonly=False)
    charge = fields.Integer(string="Charge")
    sale_id = fields.Many2one('transport.quotation', string="Quotation")
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)
    company_id = fields.Many2one('res.company', string="Company", help='company', default=lambda self: self.env.company)
    uom_id = fields.Many2one('uom.uom', string="UOM", related='product_id.uom_id')
    untaxed_total = fields.Monetary("Untaxed Amount", compute='onchange_qty')
    discount = fields.Float(string="Discount", digits='Discount')
    analytic_id = fields.Many2one('account.analytic.account', string="Analytic Account")


    @api.onchange('price_unit', 'qty', 'tax_ids', 'discount')
    def onchange_qty(self):
        for rec in self:
            discount = rec.discount
            price_unit = (rec.discount * (rec.price_unit * rec.qty)) / 100
            if not discount:
                price_unit = (rec.price_unit * rec.qty)
            rec.untaxed_total = price_unit
            if rec.tax_ids:
                tax_amount = 0
                for tax in rec.tax_ids:
                    tax_amount += price_unit * (tax.amount / 100)
                rec.amount_tax = tax_amount
                rec.sub_total = price_unit + tax_amount
            else:
                rec.amount_tax = 0
                rec.sub_total = price_unit

    @api.onchange('product_id')
    def onchange_product_id(self):
        """updating price unit as product sale price"""
        for rec in self:
            rec.price_unit = rec.product_id.lst_price if rec.product_id else False

        # self.untaxed_total = (self.price_unit * self.qty)
        # if self.tax_ids:
        #     tax_amount = 0
        #     for tax in self.tax_ids:
        #         tax_amount += (self.price_unit * self.qty) * (tax.amount / 100)
        #     self.amount_tax = tax_amount
        #     self.sub_total = (self.price_unit * self.qty) + tax_amount
        # else:
        #     self.amount_tax = 0
        #     self.sub_total = self.price_unit * self.qty

    # @api.depends('product_id', 'tax_ids')
    # def _compute_tax(self):
    #     self.tax_ids = False
    #     self.amount_tax = False
    #     for line in self:
    #         if line.tax_ids:
    #             taxes = line.tax_ids.compute_all(
    #                 line.price_unit,
    #                 line.qty,
    #                 line.product_id,
    #                 line.hti_id.partner_id
    #             )
    #             line.amount_tax = taxes['total_included'] - taxes['total_excluded']
