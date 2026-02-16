from odoo import _, api, fields, models

class EventCancelWizard(models.TransientModel):
    _name = 'event.cancel.wizard'

    name = fields.Many2one('event.reasons', string='Reason for Cancelling')
    description = fields.Text(string='Description')
    event_id = fields.Many2one('event.event',string='Event')

    def action_ok(self):
        for rec in self.event_id:
            rec.reason = self.name
            rec.description = self.description
            stage = self.env['event.stage'].search([('pipe_cancel', '=', True)])
            for stag in stage:
                rec.stage_id = stag.id

    def action_discard(self):
        print("discard")

class PaymentLinkWizard(models.TransientModel):
    _inherit = 'payment.link.wizard'
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        res_id = self.env.context.get('active_id')
        res_model = self.env.context.get('active_model')
        if res_id and res_model:
            res.update({'res_model': res_model, 'res_id': res_id})
            res.update(
                self.env[res_model].browse(res_id)._get_default_payment_link_values()
            )
        return res