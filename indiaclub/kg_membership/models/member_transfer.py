from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class MemberCorporateTransfer(models.Model):
    _name = 'member.corporate.transfer'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Member Corporate Transfer'

    corporate_id = fields.Many2one('res.partner', 'Corporate')
    new_corporate_id = fields.Many2one('res.partner', 'Corporate')
    member_id = fields.Many2one('res.partner', 'Member')
    name = fields.Char('Name')
    old_member_id = fields.Char('Old Membership No')
    old_member_name = fields.Char('Old Member Name')
    old_member_name_id= fields.Many2one('res.partner','Old Member Name')
    new_member_id = fields.Char('New Member No')
    transfer_by = fields.Many2one('res.users', 'Transfer By', default=lambda self: self.env.user)
    remarks = fields.Text("Remarks")
    date = fields.Datetime('Transfer Date', default=fields.Datetime.now)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approve', 'Approved'),
        ('reject', 'Reject'),
        ('cancel', 'Cancelled'),
    ], string="State", required=True, tracking=True, default='draft')
    max_nos_allowed = fields.Integer(string='Max Nos Allowed',readonly=True)

    @api.onchange('member_id')
    def onchange_member_id(self):
        if self.member_id:
            self.corporate_id = self.member_id.corporate_id.id
            self.old_member_id = self.member_id.membership_no
            self.old_member_name = self.member_id.name
            self.max_nos_allowed = self.member_id.corporate_id.max_no_allowed

        else:
            self.corporate_id = False
            self.old_member_id = False
            self.old_member_name = False
    @api.depends('new_corporate_id')
    @api.onchange('new_corporate_id')
    def onchange_corporate(self):
        self.max_nos_allowed = self.new_corporate_id.max_no_allowed

    @api.model
    def create(self, vals_list):
        vals_list['name'] = self.env['ir.sequence'].next_by_code(
            'corporate.transfer.sequence') or 'New'
        res = super(MemberCorporateTransfer, self).create(vals_list)
        return res

    def action_approve(self):
        if self.state == 'draft' and self.new_corporate_id:
            self.state = 'approve'
            corporate = self.env['res.partner'].search(
                [('corporate_id', '=', self.new_corporate_id.id),('status','=','active')])
            count = len(corporate)
            no_allowed = self.new_corporate_id.max_no_allowed
            if not self.old_member_name_id:
                if count > no_allowed:
                    raise ValidationError(_("Limit for creating corporate member exceedss"))
            self.member_id.corporate_id = self.new_corporate_id.id
            self.member_id.onchange_corporate_id()
            if self.old_member_name_id:
                self.old_member_name_id.write({'status':'transfer'})
                history_vals = {
                    'new_member_id': self.member_id.id,
                    'corporate_id': self.new_corporate_id.id,
                    'old_member_id': self.old_member_name_id.id,
                    'new_member_no': self.member_id.membership_no,
                    'old_member_no': self.old_member_name_id.membership_no,
                    'transferred_date': fields.Datetime.now(),
                }
                print(f"📝 History record prepared: {history_vals}")

                self.new_corporate_id.write({
                    'history_ids': [(0, 0, history_vals)]
                })
                self.old_member_name_id.onchange_corporate_id()


    def action_cancel(self):
        self.state = 'cancel'

    def action_reject(self):
        self.state = 'reject'
