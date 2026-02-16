from odoo import fields, models, Command, api, _
from odoo.exceptions import UserError, ValidationError


class PaymentInherit(models.Model):
    _inherit = 'account.payment'

    inter_move_ids = fields.Many2many('account.move', string='Inter-Company Entries', copy=False)
    fund_transfer_ids = fields.One2many('fund.transfer.lines', 'payment_id', string='Inter-company Fund Transfer')
    is_intercompany_transfer = fields.Boolean("Is Inter-Company Transfer", copy=False)

    def action_post(self):
        """
        Supering action_post method to create split entry in account
        :return:
        """
        res = super(PaymentInherit, self).action_post()
        move_obj = self.env['account.move'].sudo()
        for rec in self:
            if rec.is_intercompany_transfer and rec.fund_transfer_ids:
                if sum(rec.fund_transfer_ids.mapped('amount')) > rec.amount:
                    raise ValidationError(_('The total amount for inter-company transfers exceeds the specified amount.'))
                if rec.payment_type == 'inbound':
                    if not rec.partner_id.property_account_receivable_id:
                        raise UserError(_("Partner does not have an receivable account !"))

                    # if not rec.journal_id.default_account_id:
                    #     raise UserError(_("The journal does not have a default account !"))
                    #
                    # ib_debit_vals = {
                    #     'name': rec.move_id.name,
                    #     'account_id': rec.partner_id.property_account_receivable_id.id,
                    #     'journal_id': rec.journal_id.id,
                    #     'partner_id': rec.partner_id.id,
                    #     'date': rec.date,
                    #     'debit': 0,
                    #     'credit': rec.amount,
                    # }
                    # ib_credit_vals = {
                    #     'name': rec.move_id.name,
                    #     'account_id': rec.journal_id.default_account_id.id,
                    #     'partner_id': rec.partner_id.id,
                    #     'journal_id': rec.journal_id.id,
                    #     'date': rec.date,
                    #     'debit': rec.amount,
                    #     'credit': 0,
                    # }
                    # vals = {
                    #     'ref': rec.move_id.name,
                    #     'journal_id': rec.company_id.journal_id.id,
                    #     'date': rec.date,
                    #     'line_ids': [(0, 0, ib_debit_vals), (0, 0, ib_credit_vals)]
                    # }
                    # inbound_move = self.env['account.move'].create(vals)
                    # rec.inter_move_ids |= inbound_move
                    # inbound_move.message_post(
                    #     body="Move created from an Inter company payment %s from %s" % (rec.move_id.name, rec.company_id.name))

                    ib_val_lst = []
                    ib_credit_vals = {
                        'name': rec.move_id.name,
                        'account_id': rec.partner_id.property_account_receivable_id.id,
                        'journal_id': rec.journal_id.id,
                        'partner_id': rec.partner_id.id,
                        'date': rec.date,
                        'debit': sum(rec.fund_transfer_ids.mapped('amount')),
                        'credit': 0,
                    }
                    ib_val_lst.append((0, 0, ib_credit_vals))
                    for fund in rec.fund_transfer_ids:
                        if not fund.company_id.related_account_id:
                            raise UserError(
                                _("%s Company does not have related account for inter-company fund transfer" % fund.company_id.name))
                        ib_debit_vals = {
                            'name': rec.move_id.name + ' - ' + fund.description,
                            'account_id': fund.company_id.related_account_id.id,
                            'journal_id': rec.journal_id.id,
                            'partner_id': fund.company_id.partner_id.id,
                            'date': rec.date,
                            'debit': 0,
                            'credit': fund.amount,
                        }
                        ib_val_lst.append((0, 0, ib_debit_vals))
                        # Entries in particular entity
                        company_related_account = rec.company_id.with_company(fund.company_id.id).related_account_id.id
                        if not company_related_account:
                            raise UserError(
                                _("%s Company does not have related account for inter-company fund transfer" % fund.company_id.with_company(
                                    fund.company_id.id).name))
                        ib_debit_comp_vals = {
                            'name': rec.move_id.name + " - " + fund.description,
                            'account_id': company_related_account,
                            'partner_id': rec.company_id.partner_id.id,
                            'journal_id': fund.company_id.with_company(fund.company_id.id).journal_id.id,
                            'date': rec.date,
                            'debit': fund.amount,
                            'credit': 0,
                            'company_id': fund.company_id.id,
                        }
                        company_account_acc = fund.company_account_id.with_company(fund.company_id.id).account_id.id
                        if not company_account_acc:
                            raise UserError(_("%s company does not have account for %s" % (
                                fund.company_id.name, fund.company_account_id.with_company(fund.company_id.id).name)))
                        ib_credit_comp_vals = {
                            'name': rec.move_id.name + " - " + fund.description,
                            'partner_id': fund.partner_id.id,
                            'account_id': company_account_acc,
                            'journal_id': fund.company_id.with_company(fund.company_id.id).journal_id.id,
                            'date': rec.date,
                            'debit': 0,
                            'credit': fund.amount,
                            'company_id': fund.company_id.id,
                        }
                        company_journal_acc = fund.company_id.with_company(fund.company_id.id).journal_id
                        if not company_journal_acc:
                            raise UserError(
                                _("%s company does not have Journal for Inter company Transfer" % fund.company_id.name))
                        comp_vals = {
                            'ref': rec.move_id.name + " - " + fund.description,
                            'journal_id': company_journal_acc.id,
                            'date': rec.date,
                            'company_id': fund.company_id.id,
                            'line_ids': [(0, 0, ib_debit_comp_vals), (0, 0, ib_credit_comp_vals)]
                        }
                        inter_company_move = fund.inter_company_move_id.with_context(
                            company_id=fund.company_id.id).sudo()
                        if inter_company_move:
                            # inter_company_move.button_draft()
                            inter_company_move.write(
                                {'line_ids': [(5, 0, 0), (0, 0, ib_debit_comp_vals), (0, 0, ib_credit_comp_vals)]})
                            # inter_company_move.action_post()

                        else:
                            ib_company_move = move_obj.with_context(company_id=fund.company_id.id).sudo().create(
                                comp_vals)
                            rec.inter_move_ids |= ib_company_move
                            ib_company_move.sudo().message_post(
                                subject="Inter-Company Transaction - %s" % rec.move_id.name,
                                body="Move created for %s from %s " % (
                                    fund.company_account_id.name, rec.company_id.name))
                            fund.inter_company_move_id = ib_company_move.id
                    ib_entity_vals = {
                        'ref': rec.move_id.name,
                        'journal_id': rec.company_id.journal_id.id,
                        'date': rec.date,
                        'line_ids': ib_val_lst
                    }
                    company_existing_move = rec.inter_move_ids.filtered(lambda m: m.company_id == rec.company_id)
                    if rec.inter_move_ids and company_existing_move:
                        company_existing_move.sudo().write({'line_ids': [(5, 0, 0)] + ib_val_lst})
                    else:
                        inbound_entity_move = move_obj.create(ib_entity_vals)
                        rec.inter_move_ids |= inbound_entity_move
                        inbound_entity_move.message_post(
                            body="Move created from an Inter company payment %s from %s" % (
                                rec.move_id.name, rec.company_id.name))
                else:
                    if not rec.partner_id.property_account_receivable_id:
                        raise UserError(_("Partner does not have an receivable account !"))

                    # if not rec.journal_id.default_account_id:
                    #     raise UserError(_("The journal does not have a default account !"))
                    # ob_debit_vals_1 = {
                    #     'name': rec.move_id.name,
                    #     'account_id': rec.partner_id.property_account_payable_id.id,
                    #     'journal_id': rec.journal_id.id,
                    #     'partner_id': rec.partner_id.id,
                    #     'date': rec.date,
                    #     'debit': rec.amount,
                    #     'credit': 0,
                    # }
                    # ob_credit_vals_2 = {
                    #     'name': rec.move_id.name,
                    #     'account_id': rec.journal_id.default_account_id.id,
                    #     'partner_id': rec.partner_id.id,
                    #     'journal_id': rec.journal_id.id,
                    #     'date': rec.date,
                    #     'debit': 0,
                    #     'credit': rec.amount,
                    # }
                    # vals = {
                    #     'ref': rec.move_id.name,
                    #     'journal_id': rec.company_id.journal_id.id,
                    #     'date': rec.date,
                    #     'line_ids': [(0, 0, ob_debit_vals_1), (0, 0, ob_credit_vals_2)]
                    # }
                    # outbound_move = move_obj.create(vals)
                    # rec.inter_move_ids |= outbound_move
                    # outbound_move.message_post(
                    #     body="Move created from an Inter company payment %s from %s" % (rec.move_id.name, rec.company_id.name))
                    ob_val_lst = []
                    ob_credit_vals = {
                        'name': rec.move_id.name,
                        'account_id': rec.partner_id.property_account_payable_id.id,
                        'journal_id': rec.journal_id.id,
                        'partner_id': rec.partner_id.id,
                        'date': rec.date,
                        'debit': 0,
                        'credit': sum(rec.fund_transfer_ids.mapped('amount')),
                    }
                    ob_val_lst.append((0, 0, ob_credit_vals))
                    for fund in rec.fund_transfer_ids:
                        if not fund.company_id.related_account_id:
                            raise UserError(
                                _("%s Company does not have related account for inter-company fund transfer" % fund.company_id.name))
                        ob_debit_vals = {
                            'name': rec.move_id.name + ' - ' + fund.description,
                            'account_id': fund.company_id.related_account_id.id,
                            'journal_id': rec.journal_id.id,
                            'partner_id': fund.company_id.partner_id.id,
                            'date': rec.date,
                            'debit': fund.amount,
                            'credit': 0,
                        }

                        ob_val_lst.append((0, 0, ob_debit_vals))
                        # Entries in particular entity
                        company_rel_acc = rec.company_id.with_company(fund.company_id.id).related_account_id.id

                        if not company_rel_acc:
                            raise UserError(
                                _("%s Company does not have related account for inter-company fund transfer" % fund.company_id.with_company(
                                    fund.company_id.id).name))
                        ob_debit_comp_vals = {
                            'name': rec.move_id.name + " - " + fund.description,
                            'account_id': company_rel_acc,
                            'partner_id': rec.company_id.partner_id.id,
                            'journal_id': fund.company_id.with_company(fund.company_id.id).journal_id.id,
                            'date': rec.date,
                            'debit': 0,
                            'credit': fund.amount,
                            'company_id': fund.company_id.id,
                        }
                        company_acc = fund.company_account_id.with_company(fund.company_id.id).account_id.id
                        if not company_acc:
                            raise UserError(_("%s company does not have account for %s" % (
                                fund.company_id.name, fund.company_account_id.with_company(fund.company_id.id).name)))
                        ob_credit_comp_vals = {
                            'name': rec.move_id.name + " - " + fund.description,
                            'partner_id': fund.partner_id.id,
                            'account_id': company_acc,
                            'journal_id': fund.company_id.with_company(fund.company_id.id).journal_id.id,
                            'date': rec.date,
                            'debit': fund.amount,
                            'credit': 0,
                            'company_id': fund.company_id.id,
                        }
                        company_journal = fund.company_id.with_company(fund.company_id.id).journal_id
                        if not company_journal:
                            raise UserError(
                                _("%s company does not have Journal for Inter company Transfer" % fund.company_id.name))
                        comp_vals = {
                            'ref': rec.move_id.name + " - " + fund.description,
                            'journal_id': company_journal.id,
                            'date': rec.date,
                            'company_id': fund.company_id.id,
                            'line_ids': [(0, 0, ob_debit_comp_vals), (0, 0, ob_credit_comp_vals)]
                        }
                        inter_company_move = fund.inter_company_move_id.with_context(
                            company_id=fund.company_id.id).sudo()
                        if inter_company_move:
                            inter_company_move.write(
                                {'line_ids': [(5, 0, 0), (0, 0, ob_debit_comp_vals), (0, 0, ob_credit_comp_vals)]})
                        else:
                            ob_company_move = move_obj.with_context(company_id=fund.company_id.id).sudo().create(
                                comp_vals)
                            rec.inter_move_ids |= ob_company_move
                            fund.inter_company_move_id = ob_company_move.id
                            ob_company_move.message_post(
                                subject="Inter-Company Transaction - %s" % rec.move_id.name,
                                body="Move created for %s from %s " % (
                                    fund.company_account_id.name, rec.company_id.name))
                    ob_entity_vals = {
                        'ref': rec.move_id.name,
                        'journal_id': rec.company_id.journal_id.id,
                        'date': rec.date,
                        'line_ids': ob_val_lst
                    }
                    company_existing_move = rec.inter_move_ids.filtered(lambda m: m.company_id == rec.company_id)
                    if rec.inter_move_ids and company_existing_move:
                        company_existing_move.sudo().write({'line_ids': [(5, 0, 0)] + ob_val_lst})
                    else:
                        outbound_entity_move = move_obj.create(ob_entity_vals)
                        rec.inter_move_ids |= outbound_entity_move
                        outbound_entity_move.message_post(
                            body="Move created from an Inter company payment %s from %s" % (
                                rec.move_id.name, rec.company_id.name))
                for entry in rec.inter_move_ids:
                    entry.sudo().action_post()
        return res

    def view_inter_company_entry(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Inter-Company Entries',
            'res_model': 'account.move',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.inter_move_ids.ids)],
        }

    def action_draft(self):
        res = super(PaymentInherit, self).action_draft()
        if self.is_intercompany_transfer:
            for rec in self.inter_move_ids:
                rec.button_draft()
        return res

    def action_cancel(self):
        res = super(PaymentInherit, self).action_cancel()
        if self.is_intercompany_transfer:
            for rec in self.inter_move_ids:
                rec.button_cancel()
        return res


class FundTransfer(models.Model):
    _name = 'fund.transfer.lines'
    _description = 'Fund Transfer'

    def _company_domain(self):
        companies = self.env['res.company'].sudo().search([('id', '!=', self.env.company.id)])
        return [('id', 'in', companies.ids)]

    payment_id = fields.Many2one('account.payment', string='Payment')
    journal_voucher_id = fields.Many2one('journal.voucher', string='Journal Voucher')
    partner_id = fields.Many2one('res.partner', string='Partner', )
    company_account_id = fields.Many2one('company.accounts', string='Payment for', required=True)
    description = fields.Char("Description", required=True)
    amount = fields.Monetary(string="Amount")
    sequence = fields.Integer(default=10)
    currency_id = fields.Many2one('res.currency', string='Currency', required=True, help="Currency",
                                  default=lambda self: self.env.user.company_id.currency_id)
    related_account_id = fields.Many2one('account.account',
                                         string="Related Account", related='company_id.related_account_id',
                                         domain="[('deprecated', '=', False), ('account_type', '=', 'asset_cash')]",
                                         help="This account will be used for inter-company fund transfer",
                                         required=False, company_dependent=True, readonly=False)
    company_id = fields.Many2one('res.company', string='Company', required=True, domain=_company_domain)
    inter_company_move_id = fields.Many2one('account.move', string="Inter company Entry", copy=False,
                                            help="Used to update lines in the existing entry when the payment is set to draft and confirmed again.")

    def create(self, vals_lis):
        self = self.sudo()
        res = super(FundTransfer, self).create(vals_lis)
        return res
