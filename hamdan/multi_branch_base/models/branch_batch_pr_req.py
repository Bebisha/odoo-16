from odoo import models, fields, api


class BatchRequisition(models.TransientModel):
    _inherit = "batch.pr.requisition"

    branch_id = fields.Many2one('res.branch', string="Branch")

    @api.depends('company_id')
    def _compute_allowed_branch_ids(self):
        for so in self:
            so.allowed_branch_ids = self.env.user.branch_ids.ids

    allowed_branch_ids = fields.Many2many('res.branch', store=True,
                                          string="Allowed Branches",
                                          compute='_compute_allowed_branch_ids')

    @api.onchange('branch_id')
    def onchange_branch_id(self):
        self.requisition_line_ids = False
        self.pr_requisition_ids = False
        if self.branch_id:
            return {
                'domain': {
                    'pr_requisition_ids': [
                        ('branch_id', '=', self.branch_id.id)
                    ]
                }
            }
