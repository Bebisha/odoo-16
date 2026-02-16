import re
from datetime import date
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools.populate import compute


class KGAccountMove(models.Model):
    _inherit = 'account.move'

    trn = fields.Char(string='TRN', related='partner_id.vat')
    event_id = fields.Many2one('event.event', string='Event', store=True, domain=[('invoiced', '=', False)], copy=False, tracking=True)
    contact_person_id = fields.Many2one('res.partner', string='Contact Person')
    kind_attention = fields.Char(string='Kind Attention')
    # partner_id = fields.Many2one(
    #     'res.partner',
    #     string='Partner',
    #     readonly=True,
    #     tracking=True,
    #     states={'draft': [('readonly', False)]},
    #     inverse='_inverse_partner_id',
    #     domain="['|', ('status', '=', 'active'), ('membership_no', '=', False)]",
    #     check_company=True,
    #     change_default=True,
    #     ondelete='restrict',
    # )

    @api.onchange('event_id')
    def onchange_event_id(self):
        """ Function to limit access of changing event_id to accounts admin """
        if not self.env.user.has_group('account.group_account_manager'):
            raise UserError("Only Administrator can change an event in invoices!")

    def button_draft(self):
        group_receptionist = self.env.ref('kg_membership.group_receptionist')
        if group_receptionist.id in self.env.user.groups_id.ids:
            current_date = fields.Date.today()
            invoice_date = self.invoice_date
            if invoice_date:
                if current_date > invoice_date:
                    raise UserError("You are not allowed to reset to draft after the invoice creation date.")
        return super(KGAccountMove, self).button_draft()

    def action_register_payment(self):
        group_receptionist = self.env.ref('kg_membership.group_receptionist')
        if group_receptionist.id in self.env.user.groups_id.ids:
            current_date = fields.Date.today()
            invoice_date = self.invoice_date
            if invoice_date:
                if current_date > invoice_date:
                    raise UserError("You are not allowed to register payment after the invoice creation date.")
        return super(KGAccountMove, self).action_register_payment()

    # @api.constrains('event_id')
    # @api.onchange('event_id')
    # def _onchange_event_id(self):
    #     for rec in self:
    #         if rec.event_id:
    #             rec.invoice_line_ids = False
    #             invoice_line_vals = []
    #             account = rec.event_id.hall_id.event_account_id
    #             if account:
    #                 account_id = account[0].id
    #             dubai_municipality_fee_tax = self.env['account.tax'].search([('name', '=', 'Municipality fee @7%')],
    #                                                                         limit=1)
    #             taxes = dubai_municipality_fee_tax if dubai_municipality_fee_tax else self.env[
    #                 'account.tax']
    #
    #             for package_line in rec.event_id.package_ids:
    #                 taxes |= package_line.products_id.taxes_id
    #             invoice_line_vals.append((0, 0, {
    #                 'name': rec.event_id.name,
    #                 'quantity': rec.event_id.pax_no,
    #                 'price_unit': rec.event_id.fnb_charges_per_pax,
    #                 'account_id': account[0].id if account else None,
    #                 'tax_ids': [(6, 0, taxes.ids)],
    #             }))
    #             if rec.event_id.additional_item_ids:
    #                 for additional_item_line in rec.event_id.additional_item_ids:
    #                     invoice_line_vals.append((0, 0, {
    #                         'product_id': additional_item_line.products_id.id,
    #                         'quantity': additional_item_line.qty,
    #                         'price_unit': additional_item_line.price,
    #                         'product_uom_id': additional_item_line.uom.id,
    #                     }))
    #             rec.invoice_line_ids = invoice_line_vals
    #             rec.partner_id = rec.event_id.partner_id.id if rec.event_id.partner_id else rec.event_id.member_id.id
    #         else:
    #             pass

    # def action_post(self):
    #     res = super(KGAccountMove, self).action_post()
    #     if self.event_id:
    #         self.event_id.write({'invoice_ids': [(4, 0, self.id)]})
    #     return res

    @api.model
    def create(self, values):
        new_move = super(KGAccountMove, self).create(values)
        for line in new_move.line_ids.filtered(
                lambda x: x.account_id.account_type in ['liability_current', 'asset_current']):
            tax_product_ids = new_move.invoice_line_ids.filtered(
                lambda l: any(t.repartition_type == 'tax' for t in l.tax_ids.invoice_repartition_line_ids)
            )
            product_ids = tax_product_ids.mapped('product_id').ids

            line.write({'product_ids': [(6, 0, product_ids)]})

        return new_move

    class KGAccountMoveLine(models.Model):
        _inherit = 'account.move.line'

        trn = fields.Char(string='TRN', related='partner_id.vat')
        taxable_amount = fields.Float(string="Taxable Amount", compute='compute_taxable_amount')
        product_ids = fields.Many2many('product.product', string='Products')
        group_id = fields.Many2one('account.group', string='Account Group', compute='compute_account_group', store=True)
        membership_no = fields.Char(String="Membership Number", compute='_compute_membership_no')

        @api.depends('partner_id')
        def _compute_membership_no(self):
            for rec in self:
                if rec.partner_id:
                    rec.membership_no = rec.partner_id.membership_no
                else:
                    rec.membership_no = False

        @api.depends('credit', 'debit')
        def compute_taxable_amount(self):
            for rec in self:
                if rec.credit:
                    rec.taxable_amount = rec.credit
                else:
                    rec.taxable_amount = rec.debit

        @api.depends('account_id')
        def compute_account_group(self):
            for rec in self:
                rec.group_id = rec.account_id.group_id.id


class KGAccountJornal(models.Model):
    _inherit = 'account.journal'

    def _inverse_check_next_number(self):
        for journal in self:
            if journal.check_next_number and not re.match(r'^[0-9]+$', journal.check_next_number):
                raise ValidationError(_('Next Check Number should only contains numbers.'))
            checks = self.env['account.payment'].search([
                ('journal_id', '=', journal.id),
            ])
            existing_checks = checks.mapped('check_number')

            if journal.check_next_number in existing_checks:
                raise ValidationError(_(
                    "The check number already exists. Please use a different one.",
                ))
            if journal.check_sequence_id:
                journal.check_sequence_id.sudo().number_next_actual = int(journal.check_next_number)
                journal.check_sequence_id.sudo().padding = len(journal.check_next_number)
