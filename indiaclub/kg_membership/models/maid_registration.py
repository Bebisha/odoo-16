from odoo import _, api, fields, models

class MaidRegistration(models.Model):
    _name = 'maid.registration'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Reference')
    member_name = fields.Many2one('res.partner',required=True)
    membership_no = fields.Char(string='Membership No')
    pp_no = fields.Char(string='Passport No')
    issue_place = fields.Many2one('res.country',string='Issued Place')
    pp_validity = fields.Date(string='Passport Validity')
    dob = fields.Date(string='Date of Birth')
    plob = fields.Many2one('res.country',string='Place of Birth')
    visa_validity = fields.Date(string='Visa valid till')
    emirates_id = fields.Char(string='Emirates ID')



    maid_name = fields.Char(string='Name')
    is_maid = fields.Boolean(string='Is Maid')
    maid_membership_no = fields.Char(string='Membership No')
    maid_pp_no = fields.Char(string='Passport No')
    maid_issue_place = fields.Many2one('res.country',string='Issued Place')
    maid_pp_validity = fields.Date(string='Passport Validity')
    maid_dob = fields.Date(string='Date of Birth')
    maid_plob = fields.Many2one('res.country',string='Place of Birth')
    maid_visa_validity = fields.Date(string='Visa valid till')
    maid_emirates_id = fields.Char(string='Emirates ID')
    amount = fields.Float(string='Amount',compute='compute_maid_charge')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approve', 'Approved'),
        ('reject', 'Rejected'),
        ('cancel', 'Cancelled'),
    ], string="States", tracking=True, default='draft')
    maid_id = fields.Many2one('res.partner')

    def compute_maid_charge(self):
        maid_prod = self.env['product.template'].search([('name','=','maid Charge')])
        self.amount = maid_prod.list_price

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('maids.registration') or _('New')
        request = super(MaidRegistration, self).create(vals)
        return request

    def action_approve(self):
        partner = self.env['res.partner'].create({
            'name':self.maid_name,
            'is_maid':True,
            'visa_validity':self.maid_visa_validity,
            'passport_no':self.maid_pp_no,
            'membership_no':self.name,
            'dob':self.maid_dob,
            'member_nationality':self.maid_plob.id,
            'residence_id':self.maid_emirates_id,
        })
        journal = self.env['account.journal'].search([('type', '=', 'sale')])
        mem_acc = self.env['ir.config_parameter'].sudo().get_param('membership_account_id', default=False)
        dep_product = self.env['product.template'].search([('name', '=', 'maid Charge')])
        dep_rec = self.env['member.registration.line'].search([])
        val = {
            'name': dep_product.name,
            'product_id': dep_product.id,
            'product_uom_id': dep_product.uom_id.id,
            'quantity': 1,
            'price_unit': self.amount,
            'tax_ids': False,
        }

        line = [(0, 0, val)]
        # journal = self.env['account.move'].with_context(default_move_type='out_invoice')._get_default_journal()
        journal_new = self.env['account.move'].with_context(default_move_type='out_invoice')._search_default_journal()

        invoice = self.env['account.move'].create({
            'ref': self.name or '',
            'move_type': 'out_invoice',
            'invoice_origin': self.name,
            'partner_id': partner.id,
            'journal_id': journal.id,
            'invoice_line_ids': line,

        })
        debit_line = invoice.line_ids.filtered(lambda x: x.debit)
        credit_line = invoice.line_ids.filtered(lambda x: x.credit)
        debit_line.account_id = partner.property_account_receivable_id.id
        credit_line.account_id = int(mem_acc)
        invoice.action_post()
        self.write({'state':'approve','maid_id':partner.id})
    def action_reject(self):
        self.write({'state':'reject'})

    def action_cancel(self):
        self.write({'state':'cancel'})

    @api.onchange('member_name')
    def onchange_membername(self):
        for rec in self:
            rec.membership_no = rec.member_name.membership_no
            rec.pp_no = rec.member_name.passport_no
            rec.pp_validity = rec.member_name.passport_validity
            rec.visa_validity = rec.member_name.visa_validity
            rec.plob = rec.member_name.member_nationality
            rec.emirates_id = rec.member_name.residence_id
            rec.dob = rec.member_name.dob
