from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class CorporateMembershipWizard(models.TransientModel):
    _name = "corporate.membership.wizard"
    _description = "Corporate Membership Wizard"

    action_type = fields.Selection([
        ('add', 'Add New'),
        ('replace', 'Replace Existing'),
    ], string="Type", required=True, default='add')

    replace_member_id = fields.Many2one('res.partner', string="Replace With Member"   ,domain="[('id', 'in', child_ids_domain)]")
    registration_id = fields.Many2one('member.registration', string="Registration", required=True ,)
    child_ids_domain = fields.Many2many(
        'res.partner',
        compute="_compute_child_ids_domain",
        string="Allowed Child Members",
    )

    @api.depends('registration_id','action_type')
    def _compute_child_ids_domain(self):
        for wizard in self:
            if wizard.registration_id and wizard.registration_id.corporate_id:
                wizard.child_ids_domain = wizard.registration_id.corporate_id.active_child_ids
            else:
                wizard.child_ids_domain = False

    def action_confirm(self):
        """Store wizard selection and run the full submit logic."""
        self.ensure_one()
        reg = self.registration_id


        reg.corporate_action_type = self.action_type
        if self.action_type == 'replace' and self.replace_member_id:
            reg.replace_member_id = self.replace_member_id.id
        else:
            if reg.corporate_id:
                corporate = self.env['res.partner'].search(
                    [('corporate_id', '=', reg.corporate_id.id), ('status', '=', 'active')])
                if len(corporate) > reg.corporate_id.max_no_allowed:
                    raise ValidationError(_("Limit for creating corporate member exceeds"))

        reg._submit_after_wizard()