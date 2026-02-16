# -*- coding: utf-8 -*-

import base64

from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError,AccessError


class PurchaseOrderInh(models.Model):
    _name = "purchase.order"
    _inherit = ['purchase.order', 'mail.activity.mixin', 'approval.mixin', 'mail.thread']

    def get_cmp_terms_and_conditions(self):
        return self.env.company.terms_and_conditions

    def _get_gm_user(self):
        users = self.env.ref('kg_hrms.group_general_manager').users
        if users:
            return users[0].id
        else:
            return False

    # def get_general_manager(self):
    estimation_id = fields.Many2one('crm.estimation')
    remarks = fields.Text(help="Estimation remarks")
    include_terms = fields.Boolean(string='Include Terms and Conditions', store=True)
    terms_and_conditions = fields.Html(string='Terms and Conditions', default=get_cmp_terms_and_conditions,
                                       readonly=False)

    # APPROVAL
    approvals = fields.Json('Approval Flow')
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_approver = fields.Boolean(compute='compute_is_approver')
    purchase_type = fields.Selection([('local', 'Local'), ('import', 'Import')], default='local')
    # picking_type_id = fields.Many2one('stock.picking.type',required=True)
    project_rel_id = fields.Many2one('project.project', 'Project', readonly=False)
    due_amount = fields.Float(string="Due Amount", compute='compute_invoice_amounts')
    paid_amount = fields.Float(string="Paid Amount", compute='compute_invoice_amounts')
    balance_amount = fields.Float(string="Balance Amount", compute='compute_invoice_amounts')
    milestone_line_ids = fields.One2many('purchase.milestone', 'purchase_id', string="Purchase Milestone lines")
    bill_line_ids = fields.One2many('kg.purchase.bill', 'purchase_id', string="Bill History")
    fiscal_position_id = fields.Many2one('account.fiscal.position', string='Fiscal Position',
                                         domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]")
    state = fields.Selection([
        ('draft', 'LPO'),
        ('sent', 'LPO Sent'),
        ('to approve', 'To Approve'),
        ('purchase', 'Purchase Order'),
        ('done', 'Locked'),
        ('cancel', 'Cancelled')
    ], string='Status', readonly=True, index=True, copy=False, default='draft', tracking=True)
    app_level_id = fields.Many2one('approval.template.line', string="Approval Level")
    checklist = fields.Html(string="Checklist", tracking=True)
    attention_id = fields.Many2one('res.partner', string='Attention')
    attention = fields.Char(string='Attention')
    gm_usr = fields.Many2one('res.users', string="GM", default=_get_gm_user)
    bill_approval_state = fields.Selection(string='Bill Approval', selection=[
        ('no', 'Nill'),
        ('draft', 'Draft'),
        ('request', 'Pending Approval'),
        ('approve', 'Approved'),
        ('reject', 'Rejected')], compute="_compute_bill_status")

    billing_status = fields.Selection([
        ('no', 'Nothing to Bill'),
        ('to invoice', 'Partially Billed'),
        ('invoiced', 'Fully Billed'),
    ], string='Billing Status', compute='_get_billed_status', readonly=True, copy=False, default='no')

    payment_state = fields.Selection([
        ('not_paid', 'Not Paid'),
        ('paid', 'Paid'),
        ('partial', 'Partially Paid'),
    ], string='Payment Status', readonly=True, copy=False, default='not_paid', compute='_compute_get_payment_state')

    project_details_wizard_id = fields.Many2one('purchase.details.wizard', string="purchase details wizard")
    warning = fields.Boolean(default=False)
    purchase_order_id = fields.Many2one('purchase.order', string='Purchase', compute='_compute_purchase_order_id')

    def _compute_purchase_order_id(self):
        """ compute, To store the purchase order id """
        for record in self:
            if not record.purchase_order_id:
                record.purchase_order_id = record.id

    def reject(self):
        res = super(PurchaseOrderInh, self).reject()
        if not self.approval_id.rejection_comment_required:
            notify_emails = self.approval_id.approval_lines.filtered(lambda x: x.reject_notify).mapped(
                'user_ids').mapped('partner_id.email')
            if notify_emails:
                message_body = '<html><font color="red">Purchase Order (' + str(
                    self.name) + ') rejected by <b style="text-transform: uppercase">' + str(
                    self.env.user.name) + '</b>.'
                message = self.env['mail.message'].create({
                    'model': self._name,
                    'res_id': self.id,
                    'subject': 'PO (' + str(self.name) + ') Rejected',
                    'body': message_body,
                    'author_id': self.env.user.partner_id.id,
                })
                mail = self.env['mail.mail'].sudo().create({
                    'subject': message.subject,
                    'email_from': self.env.user.partner_id.email,
                    'email_to': ",".join(notify_emails),
                    'author_id': self.env.user.partner_id.id,
                    'body_html': message_body
                })
                mail.send()
        return res

    def _compute_bill_status(self):
        for rec in self:
            rec.bill_approval_state = 'no'
            for inv in rec.invoice_ids:
                if inv.approval_state == 'draft':
                    rec.bill_approval_state = 'draft'
                    break
                elif inv.approval_state == 'request':
                    rec.bill_approval_state = 'request'
                    break
                elif inv.approval_state == 'approve':
                    rec.bill_approval_state = 'approve'
                elif inv.approval_state == 'reject':
                    rec.bill_approval_state = 'reject'

    def action_create_invoice(self):
        result = super(PurchaseOrderInh, self).action_create_invoice()
        details_list = []
        # for line in self.order_line:
        #     tot = 0
        #     lines = self.bill_line_ids.filtered(lambda r: r.po_line_id.id == line.id)
        #     if len(lines) == 0:
        #         per = line.billed_percent
        #     else:
        #         tot = sum(lines.mapped('percent'))
        #         per = line.billed_percent - tot
        #     if tot != line.billed_percent and line.billed_percent != 0:
        self.invoice_ids[-1].project_id = self.project_rel_id.id
        per = self.invoice_ids[-1].amount_total / self.amount_total if self.amount_total != 0 else 0
        details_list.append((0, 0, {'date': self.invoice_ids[-1].invoice_date,
                                    'move_id': self.invoice_ids[-1].id,
                                    'percent': per,
                                    'amount': self.invoice_ids[-1].amount_total if self.invoice_ids[
                                                                                       -1].amount_total != 0 else 0,
                                    'state': self.invoice_ids[-1].state})),
        self.bill_line_ids = details_list
        return result

    @api.onchange('partner_id', 'attention_id')
    def onchange_attention_id(self):
        return {
            'domain': {'attention_id': [('id', 'in', self.partner_id.child_ids.ids)]}}

    @api.depends('invoice_ids')
    def compute_invoice_amounts(self):
        for i in self:
            if i.invoice_ids:
                due_amount = 0
                paid_amt = 0
                balance = 0
                for inv in i.invoice_ids:
                    due_amount += inv.amount_total
                    paid_amount = inv.amount_total - inv.amount_residual
                    paid_amt += paid_amount
                    balance += inv.amount_residual_signed
                i.due_amount = due_amount
                i.paid_amount = paid_amt
                i.balance_amount = balance
            else:
                i.due_amount = 0.00
                i.paid_amount = 0.00
                i.balance_amount = 0.00

    def compute_is_approver(self):
        for rec in self:
            rec.is_approver = rec.show_approval_buttons()

    # CHECKLIST
    # def request(self):
    #     result = super(PurchaseOrderInh, self).request()
    #     # approval_dict = self.approvals
    #     # nxt_aprvl = approval_dict.get('next_approval')[0]
    #     # nxt_aprvl_level = nxt_aprvl.get('approval_line_id')
    #     # check_lst = self.env['kg.purchase.checklist'].search([('approval_level_id','=',nxt_aprvl_level)],limit=1)
    #     # if len(check_lst) == 1:
    #     #     self.app_level_id = nxt_aprvl_level
    #     #     self.checklist = check_lst.checklist
    #     return result

    # def approve(self):
    #     result = super(PurchaseOrderInh, self).approve()
    #     approval_dict = self.approvals
    #     if len(approval_dict.get('next_approval')) != 0:
    #         nxt_aprvl = approval_dict.get('next_approval')[0]
    #         nxt_aprvl_level = nxt_aprvl.get('approval_line_id')
    #         check_lst = self.env['kg.purchase.checklist'].search([('approval_level_id','=',nxt_aprvl_level)],limit=1)
    #         self.message_post(body=self.app_level_id.name + " Check List" + self.checklist)
    #         if len(check_lst) == 1:
    #             self.checklist = check_lst.checklist
    #             self.app_level_id = nxt_aprvl_level
    #     return result

    def button_cancel(self):
        result = super(PurchaseOrderInh, self).button_cancel()
        for line in self.order_line:
            line.estimation_item_line_id.po_ref = [(3, pid) for pid in self.ids]
        for line in self.estimation_id.category_line_ids.filtered(lambda x: x.po_id != []):
            line.po_id = [(3, pid) for pid in self.ids]
        return result

    def button_confirm(self):
        result = super(PurchaseOrderInh, self).button_confirm()

        if self.approval_state != 'approve':
            raise ValidationError(_("You cannot do this action without approval"))
        # if not self.milestone_line_ids:
        #     raise ValidationError('Please add a line in Milestone')

        for rec in self.order_line:
            category = self.estimation_id.category_line_ids.filtered(
                lambda l: l.category_id.product_id.id == rec.product_id.id)
            rec.estimation_item_line_id.update({
                'po_ref': [fields.Command.link(rec.order_id.id)]
            })
            category.update({
                'po_id': [fields.Command.link(rec.order_id.id)]
            })
        if self.estimation_id:
            for line in self.estimation_id.category_line_ids:
                amt = 0
                for po in line.po_id:
                    if po.state in ['purchase', 'done'] or po == self:
                        order_line = po.order_line.filtered(lambda l: l.product_id.id == line.category_id.product_id.id)
                        for pline in order_line:
                            amt += pline.price_subtotal
                line.budget_utilized = amt
                line.budget_balance = line.budget - line.budget_utilized
        # else:
        #     for i in self.milestone_line_ids:
        #         milestone_id = self.env['purchase.milestone'].create({
        #             'purchase_id': i.purchase_id.id,
        #             'vendor_id': i.vendor_id.id,
        #             'milestone_dist': i.mile
        #         })
        budget = sum(self.estimation_id.category_line_ids.item_line_ids.mapped('budget'))
        budget_utlisd = sum(self.estimation_id.category_line_ids.item_line_ids.mapped('budget_utilized'))
        if budget_utlisd > budget:
            self.estimation_id.category_line_ids.item_line_ids.is_warning_budget = True
        return result

    @api.onchange('partner_id')
    def partner_po_type(self):
        if self.partner_id:
            self.purchase_type = self.partner_id.purchase_type
            self.attention_id = False

    def action_lpo_pdf(self):
        self.write({'state': 'draft'})
        pdf_lpo = self.env['ir.actions.report']._render_qweb_pdf(
            'kg_purchase.action_report_lpo', res_ids=self.ids)
        b64_pdf = base64.b64encode(pdf_lpo[0])
        name = " Pinnacle LPO Attachment"
        lpo_pdf = self.env['ir.attachment'].create({
            'name': name,
            'type': 'binary',
            'datas': b64_pdf,
            'store_fname': name,
            'res_model': self._name,
            'res_id': self.id,
            'mimetype': 'application/pdf',
        })
        msg = '<p>Dear,</p>\n\n'
        msg += self.partner_id.name + "<br/>" + "<br/>"
        msg += 'Here is in attachment a LPO of ' + '<strong>{}</strong>'.format(self.name) + ' from ' + (
            self.company_id.name) + '.' + '<br/>' + '<br/>'
        msg += 'If you have any questions, please do not hesitate to contact us.' + '<br/>' + '<br/>' + 'Best regards,'
        load_template = self.env['mail.template'].create({
            'name': 'Purchase LPO Attachment',
            'auto_delete': True,
            'subject': self.company_id.name + " Ref({})".format(self.name),
            'body_html': msg,
            'model_id': self.env.ref('purchase.model_purchase_order').id,
        })

        self.ensure_one()
        ir_model_data = self.env['ir.model.data']
        try:
            if self.env.context.get('send_rfq', False):
                template_id = ir_model_data._xmlid_lookup('purchase.email_template_purchase_lpo_done')[2]
            else:
                template_id = ir_model_data._xmlid_lookup('purchase.email_template_purchase_lpo_done')[2]
        except ValueError:
            template_id = False
        try:
            compose_form_id = ir_model_data._xmlid_lookup('mail.email_compose_message_wizard_form')[2]
        except ValueError:
            compose_form_id = False
        ctx = dict(self.env.context or {})
        ctx.update({
            'default_model': 'purchase.order',
            'active_model': 'purchase.order',
            'active_id': self.ids[0],
            'default_res_id': self.ids[0],
            'default_use_template': bool(template_id),
            'default_composition_mode': 'comment',
            'default_email_layout_xmlid': "mail.mail_notification_layout_with_responsible_signature",
            'force_email': True,
            'mark_rfq_as_sent': False,
            'default_attachment_ids': [(6, 0, lpo_pdf.ids)],
            'default_partner_ids': self.partner_id.ids,
            'default_template_id': load_template.id
        })
        lang = self.env.context.get('lang')
        if {'default_template_id', 'default_model', 'default_res_id', 'default_attachment_ids'} <= ctx.keys():
            template = self.env['mail.template'].browse(ctx['default_template_id'])
            if template and template.lang:
                lang = template._render_lang([ctx['default_res_id']])[ctx['default_res_id']]
        self = self.with_context(lang=lang)
        if self.state in ['draft', 'sent']:
            ctx['model_description'] = _('Request for Quotation')
        else:
            ctx['model_description'] = _('Purchase Order')
        return {
            'name': _('Compose Email'),
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'mail.compose.message',
            'views': [(compose_form_id, 'form')],
            'view_id': compose_form_id,
            'target': 'new',
            'context': ctx,
        }

    @api.returns('mail.message', lambda value: value.id)
    def message_post(self, **kwargs):
        if self.env.context.get('mark_rfq_as_sent'):
            self.filtered(lambda o: o.state == 'draft').write({'state': 'sent'})
        else:
            self.filtered(lambda o: o.state == 'draft').write({'state': 'draft'})
        return super(PurchaseOrderInh, self.with_context(
            mail_post_autofollow=self.env.context.get('mail_post_autofollow', True))).message_post(**kwargs)
    is_edit = fields.Boolean(string="IS Edit Admin" ,compute ="_compute_is_edit_admin")

    def _compute_is_edit_admin(self):
        for rec in self:
            if self.env.user.has_group('sales_team.group_sale_manager'):
                rec.is_edit = True
            else:
                rec.is_edit = False



    # @api.model
    # def write(self, vals):
    #     if 'estimation_id' in vals or 'project_rel_id' in vals:
    #         if not self.env.user.has_group('base.group_system'):
    #             raise AccessError("You are not allowed to modify this field.")
    #     return super(PurchaseOrderInh, self).write(vals)


class PurchaseOrderLineInh(models.Model):
    _inherit = 'purchase.order.line'

    estimation_item_line_id = fields.Many2one('crm.estimation.category.line')
    budget = fields.Float(related='estimation_item_line_id.budget')
    billed_percent = fields.Float(compute='get_billed_percent')
    budget_utilized = fields.Float(related='estimation_item_line_id.budget_utilized')
    budget_balance = fields.Float(related='estimation_item_line_id.budget_balance')
    line_no = fields.Char('Sl.No')
    boq_line_total = fields.Float('Total(BOQ)')

    @api.depends('qty_invoiced')
    def get_billed_percent(self):
        for rec in self:
            rec.billed_percent = rec.qty_invoiced / rec.product_qty if rec.product_qty else 0
            for line in self.order_id.bill_line_ids:
                line.percent = line.move_id.amount_untaxed / self.order_id.amount_untaxed if self.order_id.amount_untaxed else 0


class PurchaseBill(models.Model):
    _name = "kg.purchase.bill"
    _description = "Billing"

    purchase_id = fields.Many2one('purchase.order')
    move_id = fields.Many2one('account.move')
    product_id = fields.Many2one('product.product')
    date = fields.Date(related='move_id.invoice_date')
    percent = fields.Float()
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('posted', 'Posted'),
            ('cancel', 'Cancelled'),
        ],
        string='Status',
        required=True,
        readonly=True,
        copy=False,
        tracking=True,
        default='draft', related='move_id.state'
    )
    po_line_id = fields.Many2one('purchase.order.line')
    currency_id = fields.Many2one(related='purchase_id.currency_id', store=True, string='Currency', readonly=True)
    amount = fields.Monetary(related='move_id.amount_total')
    amount_untaxed = fields.Monetary(related='move_id.amount_untaxed')


class PurchaseChecklist(models.Model):
    _name = "kg.purchase.checklist"
    _inherit = ['mail.thread', 'mail.activity.mixin', 'approval.mixin']
    _description = "Purchase Checklist"

    name = fields.Char('Reference', copy=False, readonly=True, default=lambda x: _('New'), required=True)
    approval_level_id = fields.Many2one('approval.template.line', string="Approval Level",
                                        domain="[('approval_id.type_id', '=', 'Purchase')]")
    checklist = fields.Html(string="Checklist")

    state = fields.Selection(selection=[
        ('draft', 'Draft'),
        ('confirm', 'Confirm'),
        ('rejected', 'Rejected')], string='Status', required=True, readonly=True, copy=False, tracking=True,
        default='draft')

    #
    def action_confirm(self):
        self.write(
            {
                "state": "confirm",
            }
        )

    @api.constrains('approval_level_id')
    def approval_level_id_constrains(self):
        if self.approval_level_id:
            lvl_id = self.env['kg.purchase.checklist'].search([('approval_level_id', '=', self.approval_level_id.id)])
            if len(lvl_id) > 1:
                raise UserError(_("Check list is already added for this approval level"))

    # def action_reject(self):
    #     self.write(
    #         {
    #             "state": "rejected",
    #         }
    #     )
    #
    # def action_reset(self):
    #     self.write(
    #         {
    #             "state": "draft",
    #         }
    #     )
    #
    # @api.model
    # def create(self, vals):
    #     if vals.get('name', _('New')) == _('New'):
    #         vals['name'] = self.env['ir.sequence'].next_by_code('kg.purchase.checklist') or _('New')
    #
    #     res = super(PurchaseChecklist, self).create(vals)
    #     return res
