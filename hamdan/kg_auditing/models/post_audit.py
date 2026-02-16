from odoo import fields, models, api, _


class PostAudit(models.Model):
    _name = 'post.audit'
    _description = 'PPost Audit'
    _rec_name = 'name'
    _inherit = 'mail.thread'

    name = fields.Char(string='Document Number', copy=False,
                       readonly=False,
                       index=True, default=lambda self: _('New'))
    company_id = fields.Many2one('res.company', 'Division', help="Company",
                                 default=lambda self: self.env.user.company_id)
    update_date = fields.Date(string="Updated As On", default=fields.Date.today())
    actioned_date = fields.Date(string="Actioned Date")
    observation = fields.Text(string="Observations")
    recommendation = fields.Text(string="Recommendation")
    audit_comments = fields.Text(string="Audit Comments")
    audited_by_id = fields.Many2one('res.users', string='Audited By')
    state = fields.Selection(
        selection=[('draft', "Draft"), ('done', 'Done'), ('cancel', "Cancelled")],
        string="State", help='Status', readonly=True, copy=False, index=True, tracking=3, default='draft')

    def request_audit(self):
        self.state = 'done'

    def cancel_audit(self):
        self.state = 'cancel'

    @api.model_create_multi
    def create(self, vals_list):
        """Function for create sequence"""
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'post_audit.sequence') or 'New'
        return super(PostAudit, self).create(vals_list)
