from odoo import models, api, fields


class PosSession(models.Model):
    """inherit model to extend"""

    _inherit = 'pos.session'

    def _loader_params_product_product(self):
        """methode to add qty_available field to pos.session"""
        result = super()._loader_params_product_product()
        result['search_params']['fields'].append('qty_available')
        return result

    @api.model
    def send_pos_session_reminder(self):
        open_sessions = self.search([('state', '=', 'opened')])
        for session in open_sessions:
            recipients = session.config_id.reminder_recipients
            if recipients:
                mail_template = self.env.ref('pos_vehicle_odometer.email_pos_session_reminder')
                to_partners = recipients.mapped('partner_id')

                # Prepare the rendering context
                template_values = {
                    'session_name': session.config_id.name,
                    'opened_by': session.user_id.name,
                    'opening_date': session.start_at.strftime('%Y-%m-%d %H:%M:%S') if session.start_at else '', }

                # Render the template with the specific session name
                rendered_body = mail_template.body_html
                rendered_subject = mail_template.subject

                # Replace the placeholder with the actual session name
                for key, value in template_values.items():
                    placeholder = f'${{{key}}}'
                    rendered_body = rendered_body.replace(placeholder, value)
                    rendered_subject = rendered_subject.replace(placeholder, value)

                email_values = {
                    'email_from': self.env.user.partner_id.email,
                    'recipient_ids': [(6, 0, to_partners.ids)],
                    'body_html': rendered_body,
                    'subject': rendered_subject,
                }

                mail_template.send_mail(session.id, email_values=email_values, force_send=True)


class PosOrderInherit(models.Model):
    _inherit = 'pos.order'

    pos_v_name = fields.Char(string="Vehicle Name")
    pos_v_no = fields.Char(string="Vehicle No")

    @api.model
    def _order_fields(self, ui_order):
        vals = super(PosOrderInherit, self)._order_fields(ui_order)
        vals['pos_v_name'] = ui_order['pos_v_name']
        return vals

