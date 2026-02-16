from odoo import fields, models, api, _


class PreAudit(models.Model):
    _name = 'pre.audit'
    _description = 'Pre Auditing'
    _rec_name = 'name'
    _inherit = 'mail.thread'

    name = fields.Char(string='Document Number', copy=False, readonly=False,
                       index=True, default=lambda self: _('New'))
    company_id = fields.Many2one('res.company', 'Division', help="Company",
                                 default=lambda self: self.env.user.company_id)
    is_cheque = fields.Boolean(default=False, compute='_compute_is_cheque')
    doc_type_id = fields.Many2one('doc.type', string='Doc Type')
    doc_date = fields.Date(string="Doc Date", default=fields.Date.today())
    cheque_date = fields.Date(string="Cheque Date")
    doc_num = fields.Char(string="Doc Number")
    cheque_num = fields.Char(string="Cheque Number")
    party = fields.Many2one('res.partner', string="Party")
    amount = fields.Monetary(string='Amount Total', help='Total Amount to be paid')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)
    finding = fields.Text(string="Finding")
    finding_category_id = fields.Many2one('finding.category',string="Finding Category")
    action = fields.Text(string="Action/Advise")
    action_description = fields.Text(string="Action Description")
    action_date = fields.Date(string="Action Date")
    action_remarks = fields.Text(string="Action Remarks")
    audited_by_id = fields.Many2one('res.users', string='Audited By')
    move_id = fields.Many2one('account.move', string='Reference Entry')
    state = fields.Selection(
        selection=[('draft', "Draft"), ('done', 'Done'), ('cancel', "Cancelled")],
        string="State", help='Status', readonly=True, copy=False, index=True, tracking=3, default='draft')

    def request_audit(self):
        self.state = 'done'

    def cancel_audit(self):
        self.state = 'cancel'

    @api.depends('doc_type_id')
    def _compute_is_cheque(self):
        self.is_cheque = False
        for rec in self:
            rec.is_cheque = rec.doc_type_id.is_cheque

    @api.model_create_multi
    def create(self, vals_list):
        """Function for create sequence"""
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'preaudit.sequence') or 'New'
        return super(PreAudit, self).create(vals_list)
