from odoo import fields, models, api, _
from odoo.exceptions import ValidationError


class KGPurchaseRequisitionTypeInherit(models.Model):
    _name = 'purchase.requisition.type'
    _description = "Purchase Requisition Type"
    _inherit = ["purchase.requisition.type", "mail.thread", "mail.activity.mixin"]

    name = fields.Char(string='Agreement Type', required=True, translate=True, tracking=True)

    @api.constrains('name')
    def _constrains_name(self):
        for rec in self:
            if rec.name:
                name_id = self.env['purchase.requisition.type'].search([('name', '=', rec.name)])
                if len(name_id) > 1:
                    raise ValidationError(_('Purchase Agreement Type Should Be Unique'))


class KGPurchaseRequisition(models.Model):
    _inherit = 'purchase.requisition'

    @api.model_create_multi
    def create(self, vals_list):
        for rec in vals_list:
            purchae_agreement_seq = self.env['ir.sequence'].next_by_code('kg.purchase.requisition.seq.code')
            update_seq = {'name': purchae_agreement_seq}
            rec.update(update_seq)
        return super(KGPurchaseRequisition, self).create(vals_list)

    def action_send_mail(self):
        self.ensure_one()
        ir_model_data = self.env['ir.model.data']

        try:
            compose_form_id = ir_model_data._xmlid_lookup('mail.email_compose_message_wizard_form')[2]
        except ValueError:
            compose_form_id = False

        try:
            template_id = ir_model_data._xmlid_lookup('kg_ultracare_purchase.email_template_purchase_agreement')[2]
        except ValueError:
            template_id = False

        ctx = dict(self.env.context or {})
        ctx.update({
            'default_model': 'purchase.requisition',
            'active_model': 'purchase.requisition',
            'active_id': self.ids[0],
            'default_res_id': self.ids[0],
            'default_use_template': bool(template_id),
            'default_template_id': template_id,
            'default_composition_mode': 'comment',
            'default_email_layout_xmlid': "mail.mail_notification_layout_with_responsible_signature",
            'force_email': True,
            'mark_rfq_as_sent': True,
        })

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
