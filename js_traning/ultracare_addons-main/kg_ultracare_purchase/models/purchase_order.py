from ast import literal_eval
from datetime import datetime, date

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    creating_date = fields.Datetime(string="Create Date", default=datetime.today())
    approval_status = fields.Selection(
        [('waiting', 'Waiting'), ('rejected', 'Rejected'), ('approved', 'Approved'),
         ('finance_approve', 'Finance Approve'), ('operations_approve', 'Operation Approve')],
        tracking=True)
    finance_ids = fields.Many2one('res.users')
    operations_ids = fields.Many2one('res.users')
    director_ids = fields.Many2one('res.users')
    is_user = fields.Boolean(string="Is User", default=False)
    is_invoice = fields.Boolean(string="Is Invoice", default=False)
    is_approved = fields.Boolean(string="Is Approved")
    is_done = fields.Boolean(string="Is Done")
    attachment = fields.One2many('purchase.attachments', "purchase_order_id", string="Attachment")
    gm_approve_exceeds = fields.Boolean(string='GM Approve', default=False, compute='_compute_gm_approve_exceeds',
                                        store=True)
    finance_approve = fields.Char(string='Finance Approve')
    finance_approve_date = fields.Datetime(string='Finance Approve Date')
    operation_approve = fields.Char(string='Operation Approve')
    operation_approve_date = fields.Datetime(string='Operation Approve Date')
    director_approve = fields.Char(string='Director Approve')
    director_approve_date = fields.Datetime(string='Director Approve Date')

    kg_is_alternative = fields.Boolean('Is Alternative', default=False)
    selected_untaxted_total = fields.Monetary(string="Selected Untaxed Amount", compute='compute_selected_total')
    selected_tax_total = fields.Monetary(string="Selected VAT Total", compute='compute_selected_total')
    selected_total = fields.Monetary(string="Selected Total", compute='compute_selected_total')

    only_date_approve = fields.Date(string="Only Date Approve", compute="compute_approve_date", store=True)

    receipt_no = fields.Many2one('stock.picking', string="Delivery Reference")

    @api.depends('date_approve')
    def compute_approve_date(self):
        for rec in self:
            if rec.date_approve:
                rec.only_date_approve = rec.date_approve.date()
            else:
                rec.only_date_approve = False

    @api.depends('order_line')
    def compute_selected_total(self):
        for i in self:
            if i.order_line:

                amt = sum(i.order_line.filtered(lambda x: x.is_select).mapped('price_subtotal'))
                tax_total = sum(i.order_line.filtered(lambda x: x.is_select).mapped('vat_amount'))
                if amt or tax_total:
                    i.selected_untaxted_total = amt
                    i.selected_tax_total = tax_total
                    i.selected_total = i.selected_untaxted_total + i.selected_tax_total
                else:
                    i.selected_untaxted_total = 0.00
                    i.selected_tax_total = 0.00
                    i.selected_total = 0.00
            else:
                i.selected_untaxted_total = 0.00
                i.selected_tax_total = 0.00
                i.selected_total = 0.00

    @api.depends('amount_total')
    def _compute_gm_approve_exceeds(self):
        for rec in self:
            mininum_amount = self.env['ir.config_parameter'].sudo().get_param('kg_ultracare_purchase.kg_minimum_amount')
            if float(mininum_amount) <= rec.amount_total:
                rec.gm_approve_exceeds = True
            else:
                rec.gm_approve_exceeds = False

    def write(self, vals):
        for po in self:
            if po.order_line and po.state == 'purchase':
                if not self.env.user.has_group('purchase.group_purchase_manager'):
                    raise UserError('You Have No Access To Update The Purchase Order Lines After Purchase Order')
            if vals.get('order_line', False):
                if self.approval_status == 'approved':
                    raise ValidationError(_('You can not add product once approval is done'))
        return super(PurchaseOrder, self).write(vals)

    @api.model_create_multi
    def create(self, vals_list):
        for i in vals_list:
            req_for_quo = self.env['ir.sequence'].next_by_code('kg.req.for.quot')
            update_seq = {'name': req_for_quo}
            i.update(update_seq)
        res = super(PurchaseOrder, self).create(vals_list)
        config_approve_users = self.env['ir.config_parameter'].sudo().get_param(
            'kg_ultracare_purchase.finance_ids', self.finance_ids)
        user_list = []
        if literal_eval(config_approve_users):
            for i in literal_eval(config_approve_users):
                users = self.env['res.users'].browse(i)
                user_list.append(users)
            approve_users = ','.join([str(elem) for elem in user_list])
            login_user = self.env.user.name
            partners = []
            subtype_ids = self.env['mail.message.subtype'].search(
                [('res_model', '=', 'purchase.order')]).ids
            for user in user_list:
                res.activity_schedule('kg_ultracare_purchase.finance_approval', user_id=user.id,
                                      note=f'User created the Purchase Order {res.name}. Please Verify and approve.')
                res.message_subscribe(partner_ids=[user.partner_id.id], subtype_ids=subtype_ids)
                partners.append(user.partner_id.id)
            body = _(u'Admin approves the design request ' + res.name + '.')
            res.message_post(body=body, partner_ids=partners)
            # message.
            res.finance_ids = self.env.user.id
            res.update({'approval_status': 'waiting'})
        else:
            raise ValidationError(_('Please select users in configuration'))
        return res

    def button_draft(self):
        res = super(PurchaseOrder, self).button_draft()
        mininum_amount = self.env['ir.config_parameter'].sudo().get_param('kg_ultracare_purchase.kg_minimum_amount')
        if float(mininum_amount) <= self.amount_total:
            self.gm_approve_exceeds = True
        else:
            self.gm_approve_exceeds = False
        self.approval_status = 'waiting'

        return res

    def button_confirm(self):
        approve_activity = self.env.ref('kg_ultracare_purchase.approve_purchase_order')
        approve_activity_2 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == approve_activity)
        approve_activity_2.action_done()
        if self.approval_status == 'approved':
            self.name = self.env['ir.sequence'].next_by_code('kg.purchase.order.seq.code')
            # for k in self.order_line:
            #     for line in k.product_id.variant_seller_ids:
            #         if line.partner_id.id == k.partner_id.id:
            #             line.price = k.price_unit
            res = super(PurchaseOrder, self).button_confirm()
            pick = self.env['stock.picking'].search([('origin', '=', self.name)])
            for i in self.order_line:
                if not i.is_select:
                    for l in pick.move_ids_without_package:
                        if l.purchase_line_id.id == i.id:
                            l.write({'state': 'draft'})
                            l.unlink()
            if self.alternative_po_ids:
                for po in self.alternative_po_ids:
                    if po.id != self.id:
                        if not any(po.order_line.filtered(lambda p: p.is_select == True)):
                            po.state = 'cancel'
            return res
        else:
            raise UserError(_("You cannot confirm until the quotation is approved"))

    def action_reject(self):
        self.approval_status = 'rejected'
        self.button_cancel()

    def action_finance_approve(self):
        approve_activity = self.env.ref('kg_ultracare_purchase.finance_approval')
        approve_activity_2 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == approve_activity)
        approve_activity_2.action_done()
        for rec in self:
            config_approve_users = self.env['ir.config_parameter'].sudo().get_param(
                'kg_ultracare_purchase.operations_ids', self.operations_ids)
            config_approve_users_finance = self.env['ir.config_parameter'].sudo().get_param(
                'kg_ultracare_purchase.finance_ids', self.finance_ids)
            prev_users = []
            for j in literal_eval(config_approve_users_finance):
                users = self.env['res.users'].browse(j)
                prev_users.append(users.name)
            user_list = []
            user_ids = []
            if literal_eval(config_approve_users):
                for i in literal_eval(config_approve_users):
                    users = self.env['res.users'].browse(i)
                    user_list.append(users)
                    user_ids.append(users.name)
                approve_users = ','.join([str(elem) for elem in user_list])
                login_user = self.env.user.name
                if login_user in prev_users:
                    partners = []
                    subtype_ids = self.env['mail.message.subtype'].search(
                        [('res_model', '=', 'purchase.order')]).ids
                    for user in user_list:
                        rec.activity_schedule('kg_ultracare_purchase.operation_approval', user_id=user.id,
                                              note=f'The user {self.env.user.name} is approved the finance approval and requested to approve the PO {rec.name}. Please Verify and approve.')
                        rec.message_subscribe(partner_ids=[user.partner_id.id], subtype_ids=subtype_ids)
                        partners.append(user.partner_id.id)
                    body = _(u'Admin approves the design request ' + rec.name + '.')
                    rec.message_post(body=body, partner_ids=partners)
                    rec.operations_ids = self.env.user.id
                    rec.approval_status = 'finance_approve'
                else:
                    raise ValidationError(_('You have no permission to approve'))
            else:
                raise ValidationError(_('Please select users in configuration'))
        self.finance_approve = self.env.user.name
        self.finance_approve_date = datetime.now()

    def invoice_due(self):
        invoice = self.env['account.move'].search(
            [('partner_id', '=', self.partner_id.id), ('move_type', '=', 'in_invoice'),
             ('invoice_date_due', '<', date.today())])
        for inv in invoice:
            if inv.payment_state == 'not_paid':
                return True

    def action_operation_approve(self):
        if self.gm_approve_exceeds != True:
            approve_activity = self.env.ref('kg_ultracare_purchase.operation_approval')
            approve_activity_2 = self.activity_ids.filtered(
                lambda l: l.activity_type_id == approve_activity)
            approve_activity_2.action_done()
            self.write({'approval_status': 'approved'})
            self.with_context({'skip_alternative_check': True}).button_confirm()
        else:
            approve_activity = self.env.ref('kg_ultracare_purchase.operation_approval')
            approve_activity_2 = self.activity_ids.filtered(
                lambda l: l.activity_type_id == approve_activity)
            approve_activity_2.action_done()
            for rec in self:
                config_approve_users = self.env['ir.config_parameter'].sudo().get_param(
                    'kg_ultracare_purchase.director_ids', self.director_ids)
                config_approve_users_operation = self.env['ir.config_parameter'].sudo().get_param(
                    'kg_ultracare_purchase.operations_ids', self.operations_ids)
                prev_users = []
                for j in literal_eval(config_approve_users_operation):
                    users = self.env['res.users'].browse(j)
                    prev_users.append(users.name)
                user_list = []
                user_ids = []
                if literal_eval(config_approve_users):
                    for i in literal_eval(config_approve_users):
                        users = self.env['res.users'].browse(i)
                        user_list.append(users)
                        user_ids.append(users.name)
                    approve_users = ','.join([str(elem) for elem in user_list])
                    login_user = self.env.user.name
                    if login_user in prev_users:
                        partners = []
                        subtype_ids = self.env['mail.message.subtype'].search(
                            [('res_model', '=', 'purchase.order')]).ids
                        for user in user_list:
                            rec.activity_schedule('kg_ultracare_purchase.director_approval', user_id=user.id,
                                                  note=f'The user {self.env.user.name} is approved the Operation Approval and requested to approve the PO {rec.name} to Director Approval. \nPlease Verify and approve.')
                            rec.message_subscribe(partner_ids=[user.partner_id.id], subtype_ids=subtype_ids)
                            partners.append(user.partner_id.id)
                        body = _(u'Admin approves the design request ' + rec.name + '.')
                        rec.message_post(body=body, partner_ids=partners)
                        rec.operations_ids = self.env.user.id
                        rec.approval_status = 'operations_approve'
                    else:
                        raise ValidationError(_('You have no permission to approve'))
                else:
                    raise ValidationError(_('Please select users in configuration'))
        self.operation_approve = self.env.user.name
        self.operation_approve_date = datetime.now()

    def action_director_approve(self):
        for rec in self:
            user_list = list(self.user_id)
            config_approve_users_director = self.env['ir.config_parameter'].sudo().get_param(
                'kg_ultracare_purchase.director_ids', self.director_ids)
            prev_users = []
            for j in literal_eval(config_approve_users_director):
                users = self.env['res.users'].browse(j)
                prev_users.append(users.name)
            if prev_users:
                login_user = self.env.user.name
                if login_user in prev_users:
                    partners = []
                    subtype_ids = self.env['mail.message.subtype'].search(
                        [('res_model', '=', 'purchase.order')]).ids
                    for user in user_list:
                        rec.activity_schedule('kg_ultracare_purchase.director_approval', user_id=user.id,
                                              note=f'The user {self.env.user.name} is approved the Operation Approval and requested to approve the PO {rec.name} to Director Approval. \nPlease Verify and approve.')
                        rec.message_subscribe(partner_ids=[user.partner_id.id], subtype_ids=subtype_ids)
                        partners.append(user.partner_id.id)
                    body = _(
                        u'The user ' + self.env.user.name + ' is approved the Operation Approval and requested to approve the PO ' + rec.name + ' to Director Approval. \nPlease Verify and approve.')
                    rec.message_post(body=body, partner_ids=partners)
                    rec.operations_ids = self.env.user.id
                    rec.approval_status = 'approved'
                else:
                    raise ValidationError(_('You have no permission to approve'))
            else:
                raise ValidationError(_('Please select users in configuration'))
        self.director_approve = self.env.user.name
        self.director_approve_date = datetime.now()

        approve_activity = self.env.ref('kg_ultracare_purchase.director_approval')
        approve_activity_2 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == approve_activity)
        approve_activity_2.action_done()
        return self.with_context({'skip_alternative_check': True}).button_confirm()

    def action_approvals(self):
        self.is_invoice = True

    def kg_purchase_order_report(self):
        return self.env.ref('kg_ultracare_purchase.purchase_order_report').report_action(self)

    def action_create_invoice(self):
        res = super(PurchaseOrder, self).action_create_invoice()
        self.receipt_no.bill_document = res['res_id']
        if len(self.picking_ids) == 1:
            self.env['account.move'].browse(res['res_id']).do_grn_description = self.picking_ids.do_grn_description
        if self.is_approved:
            return res
        if self.approval_status == 'approved':
            for i in self:
                if self.amount_total > self.partner_id.purchase_credit_limit:
                    self.invoice_due()
                    if i.date_planned:
                        today = datetime.today()
                        if i.date_planned < today:
                            self.is_invoice = True
                            self.onchange_is_invoice()
                        else:
                            return res
                    else:
                        raise UserError("Please Update the Expected Arrival Date")
                else:
                    return res
        else:
            raise ValidationError(_("Please Wait until the Purchase Order is approved"))

    def action_request_approval(self):
        if self.is_invoice:
            sale_man = self.env['ir.config_parameter'].sudo().get_param('kg_ultracare_purchase.director_ids',
                                                                        self.director_ids)
            user_list = []
            user_ids = []
            if literal_eval(sale_man):
                for i in literal_eval(sale_man):
                    users = self.env['res.users'].browse(i)
                    user_list.append(users)
                    user_ids.append(users.name)
                approve_users = ','.join([str(elem) for elem in user_list])
                login_user = self.env.user.name
                if login_user in user_list:
                    partners = []
                    subtype_ids = self.env['mail.message.subtype'].search(
                        [('res_model', '=', 'purchase.order')]).ids
                    for user in user_list:
                        self.activity_schedule('kg_ultracare_purchase.approve_purchase_order', user_id=user.id,
                                               note=f'Sales coordinator approved the Sales Quotaion ' + self.name + '. Please check and Confirm.')
                        self.message_subscribe(partner_ids=[user.partner_id.id], subtype_ids=subtype_ids)
                        partners.append(user.partner_id.id)
                    body = _(
                        u'Sales coordinator approved the Sales Quotaion ' + self.name + '. Please check and Confirm.')
                    self.message_post(body=body, partner_ids=partners)
                self.is_done = True
                self.is_invoice = False

    def action_approve(self):
        approve_activity = self.env.ref('kg_ultracare_purchase.approve_purchase_order')
        approve_activity_2 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == approve_activity)
        approve_activity_2.action_done()
        for rec in self:
            user_list = list(rec.user_id)
            config_approve_users_director = self.env['ir.config_parameter'].sudo().get_param(
                'kg_ultracare_purchase.director_ids', rec.director_ids)
            prev_users = []
            for j in literal_eval(config_approve_users_director):
                users = self.env['res.users'].browse(j)
                prev_users.append(users.name)
            if rec.user_id:
                login_user = self.env.user.name
                if login_user in prev_users:
                    partners = []
                    subtype_ids = self.env['mail.message.subtype'].search(
                        [('res_model', '=', 'purchase.order')]).ids
                    for user in user_list:
                        rec.activity_schedule('kg_ultracare_purchase.approve_purchase_order', user_id=user.id,
                                              note=f'The user {self.env.user.name} is approved the Operation Approval and requested to approve the PO {rec.name} to Director Approval. \nPlease Verify and approve.')
                        rec.message_subscribe(partner_ids=[user.partner_id.id], subtype_ids=subtype_ids)
                        partners.append(user.partner_id.id)
                    body = _(
                        u'The user ' + self.env.user.name + ' is approved the Operation Approval and requested to approve the PO ' + rec.name + ' to Director Approval. \nPlease Verify and approve.')
                    rec.message_post(body=body, partner_ids=partners)
                    rec.operations_ids = self.env.user.id
                    rec.approval_status = 'approved'
                    rec.is_user = True
                    rec.is_approved = True
            else:
                rec.is_user = False
            if rec.is_user != True:
                raise UserError(_("You have no access to approve"))

    @api.onchange('is_invoice')
    def onchange_is_invoice(self):
        if self.date_planned:
            return {
                'warning': {
                    'title': _('Warning'),
                    'message': _(
                        "Either the due date is over or the partner purchase credit limit is above for this Purchase Payment.\n Kindly click on the Send to Manager button for approval if it is neccessary..!"),
                }
            }

    def action_multi_vendor(self):
        action = {
            'name': 'Multi Vendor',
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'purchase.order.multi.vendor',
            'context': {'default_purchase_order': self.ids},
            'target': 'new'
        }
        return action

    @api.onchange('partner_ref')
    def check_vendor_ref(self):
        for rec in self:
            if rec.partner_ref:
                po_id = self.env['purchase.order'].search([('partner_ref', '=', rec.partner_ref)], limit=1)
                if po_id:
                    raise ValidationError("This vendor reference has been already used for %s" % (po_id.name))

    def action_view_invoice(self, invoices=False):
        "Written by DOJY"
        if not invoices:
            self.invalidate_model(['invoice_ids'])
            self.sudo()._read(['invoice_ids'])
            invoices = self.invoice_ids

        result = self.env['ir.actions.act_window']._for_xml_id('account.action_move_in_invoice_type')

        aml_id = self.env['account.move'].search([('invoice_origin', '=', self.name)])

        if len(invoices) > 1:
            result['domain'] = [('id', 'in', invoices.ids), ('move_type', '=', 'in_invoice'), ('id', 'in', aml_id.ids)]
        elif len(invoices) == 1:
            res = self.env.ref('account.view_move_form', False)
            form_view = [(res and res.id or False, 'form')]
            if 'views' in result:
                result['views'] = form_view + [(state, view) for state, view in result['views'] if view != 'form']
            else:
                result['views'] = form_view
            result['res_id'] = invoices.id
        else:
            result = {'type': 'ir.actions.act_window_close'}
        return result

    @api.model
    def _prepare_sale_order_line_data(self, line, company):
        return {**super(PurchaseOrder, self)._prepare_sale_order_line_data(line, company), 'tax_id': line.taxes_id}


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    is_select = fields.Boolean(string="Select", default=True)
    vat_amount = fields.Monetary(compute='_compute_vat_amount', string='VAT Amount')

    @api.depends('product_qty', 'product_uom', 'company_id')
    def _compute_price_unit_and_date_planned_and_name(self):
        """Update Price unit from Vendor Price-list"""
        res = super(PurchaseOrderLine, self)._compute_price_unit_and_date_planned_and_name()
        for rec in self:
            if rec.product_id:
                vendor_pricelist_id = self.env['product.supplierinfo'].search(
                    [('partner_id', '=', rec.order_id.partner_id.id),
                     ('product_tmpl_id', '=', rec.product_id.product_tmpl_id.id), ('active', '=', True),
                     ])

                with_date = vendor_pricelist_id.filtered(lambda
                                                             x: x.date_start and x.date_end and x.date_start <= date.today() and x.date_end >= date.today())

                if with_date:
                    vendor_pricelist_id = with_date
                else:
                    with_start_date = vendor_pricelist_id.filtered(lambda
                                                                       x: x.date_start and not x.date_end and x.date_start <= date.today())
                    if with_start_date:
                        vendor_pricelist_id = with_start_date
                    else:
                        with_end_date = vendor_pricelist_id.filtered(lambda
                                                                         x: x.date_end and not x.date_start and x.date_end >= date.today())
                        if with_end_date:
                            vendor_pricelist_id = with_end_date
                        else:
                            without_date = vendor_pricelist_id.filtered(lambda
                                                                            x: not x.date_end and not x.date_start)
                            if without_date:
                                vendor_pricelist_id = without_date

                if vendor_pricelist_id and len(vendor_pricelist_id) == 1:
                    rec.price_unit = vendor_pricelist_id.price
        return res

    @api.depends('price_subtotal', 'price_total')
    def _compute_vat_amount(self):
        for record in self:
            if record.price_total or record.price_subtotal:
                record.vat_amount = record.price_total - record.price_subtotal
            else:
                record.vat_amount = 0.00

    def action_choose(self):
        order_lines = (self.order_id | self.order_id.alternative_po_ids).mapped('order_line')
        order_lines = order_lines.filtered(
            lambda l: l.product_qty and l.product_id.id in self.product_id.ids and l.id not in self.ids)
        if order_lines:
            return order_lines.action_clear_quantities()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _("Nothing to clear"),
                'message': _("There are no quantities to clear."),
                'sticky': False,
            }
        }

    def action_clear_quantities(self):
        zeroed_lines = self.filtered(lambda l: l.state not in ['cancel', 'purchase', 'done'])
        # zeroed_lines.write({'product_qty': 0})
        zeroed_lines.write({
            'is_select': False
        })
        if len(self) > len(zeroed_lines):
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _("Some not cleared"),
                    'message': _("Some quantities were not cleared because their status is not a RFQ status."),
                    'sticky': False,
                }
            }
        return False

    # def action_purchase_history(self):
    #     res = super(PurchaseOrderLine, self).action_purchase_history()
    #     action = self.env["ir.actions.actions"]._for_xml_id("purchase.action_purchase_history")
    #     action['target'] = 'new'
    #     return res


class PurchaseAttachments(models.Model):
    _name = 'purchase.attachments'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Attach Documents Related to the purchase'

    document_name = fields.Char()
    expiry = fields.Date()
    doc_attachment_partner = fields.Many2many('ir.attachment', 'attachment_ir_purchase', 'doc_id1', 'attach_id1',
                                              string=" Attachment",
                                              help='You can attach documents', copy=False, required=True)
    purchase_order_id = fields.Many2one('purchase.order')
    product_id = fields.Many2one('product.template', string='Product')
    override_doc = fields.Boolean('Override', default=False, tracking=True,
                                  help="If set yes, creates partner even if attachments are not added")
