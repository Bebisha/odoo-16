# -*- coding: utf-8 -*-
from odoo import api, fields, models, tools, _
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import AccessDenied, UserError, ValidationError


class PurchaseOrderInherited(models.Model):
    _name = "purchase.order"
    _inherit = ['purchase.order', 'approval.mixin']

    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    purchase_type = fields.Selection([('local', 'Local Purchase Order'), ('import', 'International Purchase Order')],
                                     'Purchase Type')
    vendor_reference_date = fields.Date(string="Vendor Reference Date")
    rfq_sequence = fields.Char("RFQ sequence")
    is_dunlop = fields.Boolean(string="Is Dunlop", related='company_id.dunlop')
    is_head_quarters = fields.Boolean(string="Is Dunlop", related='company_id.head_quarters')
    is_confirm = fields.Boolean(string="Is Confirm", copy=False)
    lc_id = fields.Many2one('letter.of.credit')

    state = fields.Selection([
        ('draft', 'RFQ'),
        ('sent', 'RFQ Sent'),
        ('to approve', 'To Approve'),
        ('purchase', 'Purchase Order'),
        ('done', 'Closed'),
        ('cancel', 'Cancelled')
    ], string='Status', readonly=True, index=True, copy=False, default='draft', tracking=True)
    is_sequenced = fields.Boolean(string="Is Sequenced", copy=False,
                                  help="Used to prevent the regeneration of the PO sequence upon confirmation after resetting to draft",
                                  default=False)

    def _prepare_invoice(self):
        """override prepare_invoice function to add bill date """
        invoice_vals = super(PurchaseOrderInherited, self)._prepare_invoice()
        date = fields.Date.today()
        invoice_vals['invoice_date'] = date
        return invoice_vals

    def action_rfq_send(self):
        res = super(PurchaseOrderInherited, self).action_rfq_send()
        # for rec in self:
        #     if rec.is_done == False:
        #         raise UserError(_("The RFQ is not Approved to Send to the Customer"))
        return res

    def button_confirm(self):
        if self.is_sequenced:
            po_sequence = self.name
        res = super(PurchaseOrderInherited, self).button_confirm()
        sequence_code = False
        for rec in self:
            if not rec.is_done:
                raise UserError(_("You cannot Confirm the Purchase order without the Approval"))

        supplier_info = self.env['product.supplierinfo'].search(
            [('partner_id', '=', self.partner_id.id), ('company_id', '=', self.company_id.id)])
        for line in self.order_line:
            for supply in supplier_info:
                if supply.product_id.id == line.product_id.id:
                    supply.min_qty = line.product_qty
                    supply.purchase_id = self.id
                    # supply.tax_ids = [(6, 0, line.taxes_id.ids)]
                    supply.price = line.price_unit
                    supply.amount_tax = line.amount_tax

        if not self.is_sequenced:
            company = self.env.company
            branch_id = self.branch_id
            if not branch_id and (company.dunlop or company.transport):
                raise ValidationError(_('Please Add Branch'))

            if not company.head_quarters:
                if not branch_id:
                    if company.travel_tourism:
                        sequence_type = 'IPOTL' if self.purchase_type == 'import' else 'LPOTL'
                        sequence = f"{sequence_type}{self.env['ir.sequence'].next_by_code('purchase.order.tl') or '/'}"
                    else:
                        sequence_type = 'IPO' if self.purchase_type == 'import' else 'LPO'
                        sequence = f"{sequence_type}{self.env['ir.sequence'].next_by_code('purchase.order') or '/'}"
                else:
                    sequence_type = 'IPO' if self.purchase_type == 'import' else 'LPO'
                    if not branch_id.po_sequence_id or not branch_id.po_sequence_id.prefix:
                        raise ValidationError(_('Please Add Reference Sequence And Prefix'))
                    if branch_id.rfq_sequence_id.company_id != company:
                        raise ValidationError(_('You have selected a sequence of different company'))
                    sequence = sequence_type + branch_id.po_sequence_id.next_by_id(sequence_date=self.date_order)
            elif company.head_quarters:
                sequence_type = 'IPOHQ' if self.purchase_type == 'import' else 'LPOHQ'
                sequence = f"{sequence_type}{self.env['ir.sequence'].next_by_code('purchase.order.hq') or '/'}"
            else:
                sequence_type = 'IPO' if self.purchase_type == 'import' else 'LPO'
                sequence = f"{sequence_type}{self.env['ir.sequence'].with_company(self.company_id).next_by_code('purchase.order') or '/'}"
                if not sequence:
                    raise UserError(_("Correct Company Sequence"))
            self.name = sequence
            self.po_sequence_generated()
        else:
            self.name = po_sequence

        self.activity_schedule(
            'kg_dunlop.po_approved_mail_activity',
            user_id=self.create_uid.id,
            note=f' {self.rfq_sequence} has been confirmed')

        return res

    def approve(self):
        self = self.sudo()
        res = super(PurchaseOrderInherited, self).approve()
        # self = self.with_context(active_id=self.id, active_model=self._name)
        approval_vals = self.approvals_json
        if self.purchase_type == False and not self.is_ticket_purchase and not self.is_travel_tourism:
            raise UserError(_("Purchase Type is a mandatory field"))
        unit_price_less_than_zero = self.order_line.filtered(
            lambda x: x.price_unit <= 0 and x.display_type not in ('line_section', 'line_note'))
        if unit_price_less_than_zero:
            raise UserError(_('Product price has to be a positive value'))
        if not approval_vals.get('next_approval'):
            return self.sudo().with_context({'skip_alternative_check': True}).button_confirm()
        return res

    def request(self):
        res = super(PurchaseOrderInherited, self).request()
        if not self.order_line:
            raise ValidationError('Nothing To Purchase')
        if self.amount_total <= 0:
            raise ValidationError("Zero value RFQ cannot be sent for approval.")
        if self.purchase_type == False and not self.is_ticket_purchase and not self.is_travel_tourism:
            raise UserError(_("Purchase Type is a mandatory field"))
        if self.purchase_type == 'local' and self.currency_id:
            if self.currency_id.id != self.env.company.currency_id.id:
                raise UserError(_("The currency must be the base currency for the local purchase order!"))
        elif self.purchase_type == 'import' and self.currency_id:
            if self.currency_id.id == self.env.company.currency_id.id:
                raise UserError(_("Currency cannot be the base currency for an international purchase order!"))
        self.is_confirm = True
        return res

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            company = self.env.company
            branch_id = vals.get('branch_id')
            if not branch_id and (company.dunlop or company.transport):
                raise ValidationError(_('Please Add Branch'))
            if branch_id:
                branch = self.env['res.branch'].browse(branch_id)
                if not branch.rfq_sequence_id or not branch.rfq_sequence_id.prefix:
                    raise ValidationError(_('Please Add Reference Sequence And Prefix'))
                if branch.rfq_sequence_id.company_id != company:
                    raise ValidationError(_('You have selected a sequence of different company'))
                vals['name'] = branch.rfq_sequence_id.next_by_id(sequence_date=vals.get('date_order'))
            elif company.travel_tourism:
                vals['name'] = f"RFQTL{self.env['ir.sequence'].next_by_code('rfq.order.tl') or '/'}"
            elif company.head_quarters:
                vals['name'] = f"RFQHQ{self.env['ir.sequence'].next_by_code('rfq.order.hq') or '/'}"
            else:
                vals['name'] = f"RFQ{self.env['ir.sequence'].next_by_code('rfq.order') or '/'}"

            # branch_code = self.env['res.branch'].browse(vals['branch_id']).code if vals.get('branch_id') else ''
            # if company.dunlop:
            #     if vals.get('name', 'New') == 'New':
            #         vals['name'] = f"RFQDLP{branch_code}{self.env['ir.sequence'].next_by_code('rfq.order.dunlop') or '/'}"
            # elif company.head_quarters:
            #     if vals.get('name', 'New') == 'New':
            #         vals['name'] = f"RFQHQ{branch_code}{self.env['ir.sequence'].next_by_code('rfq.order.hq') or '/'}"
            # elif company.travel_tourism:
            #     if vals.get('name', 'New') == 'New':
            #         vals['name'] = f"RFQTL{branch_code}{self.env['ir.sequence'].next_by_code('rfq.order.tl') or '/'}"
            # elif company.transport:
            #     if vals.get('name', 'New') == 'New':
            #         vals['name'] = f"RFQTS{branch_code}{self.env['ir.sequence'].next_by_code('rfq.order.ts') or '/'}"
            # elif company.head_quarters:
            #     seq_date = fields.Date.today()
            #     if vals.get('name', 'New') == 'New':
            #         sequence_code = 'po.rfq.order.hq'
            # else:
            #     seq_date = fields.Date.today()
            #     if vals.get('name', 'New') == 'New':
            #         sequence_code = 'po.rfq.order.pers'
            # vals['name'] = self.env['ir.sequence'].next_by_code(sequence_code, sequence_date=seq_date)
            vals['rfq_sequence'] = vals['name']
            res = super(PurchaseOrderInherited, self.with_context(company_id=company.id)).create(vals)
        return res

    #
    # @api.constrains('purchase_type', 'currency_id')
    # @api.onchange('purchase_type', 'currency_id')
    # def check_purchase_type(self):
    #     if self.purchase_type == 'local' and self.currency_id:
    #         if self.currency_id.id != self.env.company.currency_id.id:
    #             raise UserError(_("The currency must be the base currency for the local purchase order!"))
    #     elif self.purchase_type == 'import' and self.currency_id:
    #         if self.currency_id.id == self.env.company.currency_id.id:
    #             raise UserError(_("Currency cannot be the base currency for an international purchase order!"))

    def write(self, vals):
        res = super(PurchaseOrderInherited, self).write(vals)
        for rec in self:
            for picking_id in rec.picking_ids:
                picking_id.origin = rec.name
            if vals.get('state') == 'purchase':
                rec.name = self.env['ir.sequence'].next_by_code('purchase.order', sequence_date=fields.Date.today())
        return res

    def button_draft(self):
        res = super(PurchaseOrderInherited, self).button_draft()
        self.is_confirm = False
        self.reset()
        return res

    def _prepare_invoice(self):
        res = super(PurchaseOrderInherited, self)._prepare_invoice()
        res['vendor_reference'] = self.partner_ref
        res['vendor_reference_date'] = self.vendor_reference_date
        return res

    def po_sequence_generated(self):
        """Function to make is sequenced_bool as True"""
        self.is_sequenced = True


class PurchaseOrderline(models.Model):
    _inherit = 'purchase.order.line'

    po_price = fields.Float(string='Last PO Price', compute='_compute_last_po_price')
    product_code = fields.Char(string="Product Code", related='product_id.default_code')
    remarks = fields.Char("Remarks")
    lc_id = fields.Many2one('letter.of.credit')
    amount_tax = fields.Float(string="Tax amount", compute='_compute_tax_amount', digits='Product Unit of Measure')
    last_po_date = fields.Datetime(string="Last PO Date")
    # comparison_tax_amount&sub_total used for rfq comparison report purpose,
    rfq_comparison_tax_amount = fields.Float(string="Comparison Tax Amount", digits='Product Price')
    rfq_comparison_sub_total = fields.Float(string="Comparison Total Amount", digits='Product Price')
    price_in_company_currency = fields.Float(string="Price In Company Currency",
                                             compute='_compute_price_in_company_currency', digits='Product Price')
    po_increase_remarks = fields.Char()
    po_increase_boolean = fields.Boolean(compute='compute_po_increase')

    @api.depends('po_price', 'price_unit')
    def compute_po_increase(self):
        for rec in self:
            last_po_price = rec.po_price
            price_unit = rec.price_unit
            rec.po_increase_boolean = False
            if last_po_price < price_unit:
                rec.po_increase_boolean = True

    @api.depends('price_unit', 'order_id.currency_id')
    def _compute_price_in_company_currency(self):
        for rec in self:
            rec.price_in_company_currency = rec.order_id.currency_id._convert(rec.price_unit,
                                                                              rec.order_id.company_id.currency_id,
                                                                              rec.order_id.company_id,
                                                                              fields.Date.today())

    @api.depends('product_id')
    def _compute_last_po_price(self):
        for rec in self:
            rec.po_price = 0
            last_po = self.env['purchase.order.line'].search(
                [('product_id', '=', rec.product_id.id), ('state', '=', 'purchase'),
                 ('currency_id', '=', rec.currency_id.id)],
                order="create_date desc", limit=1)
            if last_po:
                rec.po_price = last_po.price_unit
                rec.last_po_date = last_po.date_order

    @api.depends('price_unit', 'taxes_id', 'product_qty')
    def _compute_tax_amount(self):
        for rec in self:
            if rec.taxes_id:
                tax_results = self.env['account.tax']._compute_taxes([
                    rec._convert_to_tax_base_line_dict()
                ])
                totals = tax_results['totals']
                amount_tax = totals.get(rec.currency_id, {}).get('amount_tax', 0.0)
                rec.amount_tax = amount_tax
                if rec.amount_tax:
                    rec.rfq_comparison_tax_amount = rec.amount_tax
                    rec.rfq_comparison_sub_total = rec.price_subtotal

            else:
                rec.amount_tax = 0
                rec.rfq_comparison_sub_total = rec.price_subtotal
                rec.rfq_comparison_tax_amount = 0


class PurchaseReport(models.Model):
    """inherited purchase report"""
    _inherit = "purchase.report"

    brand_purchase_id = fields.Many2one('product.brand', string='Brand')
    origin_purchase_id = fields.Many2one('res.country', string='Origin')

    def _select(self):
        """select"""
        return super(PurchaseReport, self)._select() + \
            " ,t.brand_id as brand_purchase_id ,t.origin_id as origin_purchase_id"

    def _group_by(self):
        """group by"""
        return super(PurchaseReport, self)._group_by() + \
            " ,t.brand_id ,t.origin_id"


class LandedCostLines(models.Model):
    _inherit = 'stock.landed.cost.lines'

    # account_id = fields.Many2one('account.account', 'Account', domain=[('deprecated', '=', False)])
    @api.onchange('product_id')
    def onchange_product(self):
        if self.product_id:
            categ_account = self.product_id.categ_id.property_account_income_categ_id
            self.account_id = categ_account.id


class StockValuationAdjustmentLines(models.Model):
    _inherit = "stock.valuation.adjustment.lines"

    charge_unit_cost = fields.Monetary('Unit Price', compute='compute_charge_unit_price', readonly=True)

    @api.depends('cost_line_id')
    def compute_charge_unit_price(self):
        for rec in self:
            if rec.cost_line_id:
                rec.charge_unit_cost = rec.final_cost / rec.quantity
            else:
                rec.charge_unit_cost = False


class StockLandedCost(models.Model):
    _inherit = 'stock.landed.cost'

    is_returned = fields.Boolean(dfault=False, string="Is Returened")

    @api.onchange('cost_lines')
    def onchange_product(self):
        for rec in self.cost_lines:
            if rec.product_id:
                if rec.product_id.property_account_income_id:
                    rec.account_id = rec.product_id.property_account_income_id.id
                elif rec.product_id.categ_id.property_account_income_categ_id:
                    rec.account_id = rec.product_id.categ_id.property_account_income_categ_id.id

    @api.onchange('picking_ids')
    def onchange_picking_ids(self):
        return {
            'domain': {
                'picking_ids': [
                    ('is_returned', '=', False), ('picking_type_code', '=', 'incoming')
                ]
            }
        }


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    is_returned = fields.Boolean(dfault=False, string="Is Returned")


class StockReturnPicking(models.TransientModel):
    _inherit = 'stock.return.picking'

    def create_returns(self):
        res = super(StockReturnPicking, self).create_returns()
        active_picking_id = self.env['stock.picking'].search([('id', '=', res['context']['active_id'])])
        if active_picking_id.picking_type_code == 'incoming':
            active_picking_id.is_returned = True
        return res
