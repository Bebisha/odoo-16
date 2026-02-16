import base64

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class AffiliationRequest(models.Model):
    _name = 'affiliation.request'
    _description = 'Affiliation Request'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name', copy=False,
                       readonly=True, index=True, )
    partner_id = fields.Many2one('res.partner',string='Member')
    membership_no = fields.Char(string='Membership No')
    start_date = fields.Date(string='Start Date',)
    end_date = fields.Date(string='End Date')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirm', 'Confirm'),
        ('approve', 'Approve'),
        ('reject', 'Rejected'),
    ], string="States", required=True, tracking=True, default='draft')
    affiliation_manager_approve = fields.Boolean(default=False)
    ceo_approve = fields.Boolean(default=False)
    aff_date = fields.Date(default=fields.Date.context_today,string="Date")
    company_id = fields.Many2one("res.company", default=lambda self: self.env.company.id)
    ceo = fields.Many2one('res.users','CEO')
    aff_manager = fields.Many2one('res.users','Affiliation Manager')
    country_id = fields.Many2one('res.country.kg', string='Country')
    state_id = fields.Many2one('res.country.state.kg', string='State', domain="[('country_id', '=', country_id)]")
    club_id = fields.Many2one('kg.club', string='Club', domain="[('city_id', '=', city_id)]")
    city_id = fields.Many2one('res.city.kg', 'City', domain="[('state_id_kg', '=', state_id)]")

    @api.onchange('partner_id')
    def onchange_partner_id(self):
        self.membership_no = self.partner_id.membership_no

    @api.onchange('country_id')
    def _onchange_country_id(self):
        self.state_id = False
        self.club_id = False
        return {'domain': {'state_id': [('country_id', '=', self.country_id.id)]}}

    @api.onchange('state_id')
    def _onchange_state_id(self):
        self.club_id = False
        return {
            'domain': {'club_id': [('country_id_kg', '=', self.country_id.id), ('state_id_kg', '=', self.state_id.id)]}}


    @api.model
    def get_membership_detail(self, partner):
        if partner:
            member_id = self.env['res.partner'].sudo().search([('membership_no', '=', partner)])
            return ({
                     'partner_id_affiliation' :member_id.id,
                     'partner_name' :member_id.name,

                     })
    @api.model
    def get_states(self, country):
        if country:
            # Search for states belonging to the specified country
            states = self.env['res.country.state.kg'].search([('country_id', '=', int(country))])
            # You can further process the 'states' variable if needed
            state_data = [{'id': state.id, 'name': state.state_id.name} for state in states]
            return state_data
        else:
            # If country_id is not provided, return an empty recordset
            return []
    @api.model
    def get_city(self, state):
        if state:
            # Search for states belonging to the specified country
            citys = self.env['res.city.kg'].search([('state_id_kg', '=', int(state))])
            # You can further process the 'states' variable if needed
            city_data = [{'id': city.id, 'name': city.name} for city in citys]
            return city_data
        else:
            # If country_id is not provided, return an empty recordset
            return []

    @api.model
    def get_clubs(self, country_id, state_id, city_id):
        if country_id and state_id and city_id:
            clubs = self.env['kg.club'].sudo().search([
                ('country_id_kg', '=', int(country_id)),
                ('state_id_kg', '=', int(state_id)),
                ('city_id', '=', int(city_id)),
            ])
            club_data = [{'id': club.id, 'name': club.name} for club in clubs]
            return club_data
        elif country_id and state_id :  # Check if all IDs are provided
            clubs = self.env['kg.club'].sudo().search([
                ('country_id_kg', '=', int(country_id)),
                ('state_id_kg', '=', int(state_id)),
            ])
            club_data = [{'id': club.id, 'name': club.name} for club in clubs]
            return club_data
        else:
            return []
    def action_approve(self):
        affiliations = self.search([
            ('partner_id', '=', self.partner_id.id),
            ('city_id', '=', self.city_id.id),
            ('state', '=', 'confirm'),
            '|', '|', '|',
            '&', ('start_date', '>=', self.start_date), ('start_date', '<=', self.end_date),
            '&', ('end_date', '>=', self.start_date), ('end_date', '<=', self.end_date),
            '&', ('start_date', '<=', self.start_date), ('end_date', '>=', self.end_date),
            '&', ('start_date', '>=', self.start_date), ('end_date', '<=', self.end_date),
        ])

        # affiliations = request.env['affiliation.request'].sudo().search([
        #     ('partner_id', '=', int(kw.get('partner_id')) if kw.get('partner_id') is not None else None),
        #     ('city_id', '=', int(kw.get('city_id')) if kw.get('city_id') is not None else None),
        #     ('state', '=', 'confirm'),
        #     '|', '|', '|',
        #     '&', ('start_date', '>=', kw.get('date_begin')), ('start_date', '<=', kw.get('date_end')),
        #     '&', ('end_date', '>=', kw.get('date_begin')), ('end_date', '<=', kw.get('date_end')),
        #     '&', ('start_date', '<=', kw.get('date_begin')), ('end_date', '>=', kw.get('date_end')),
        #     '&', ('start_date', '>=', kw.get('date_begin')), ('end_date', '<=', kw.get('date_end')),
        # ])
        if  len(affiliations)>=2:
            raise ValidationError('City limit is Max')



        affiliation_manager_approval = self.env.ref('kg_membership.affiliation_manager_approval')
        activity_1 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == affiliation_manager_approval)
        not_current_user_confirm = activity_1.filtered(lambda l: l.user_id != self.env.user)

        for ccc in not_current_user_confirm:
            ccc.unlink()
        # activity_1.unlink()
        activity_2 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == affiliation_manager_approval)
        activity_2.action_done()
        receiver_1 = self.env.ref('kg_membership.group_affiliation_manager')
        receiver = self.env.ref('kg_membership.group_ceo')
        partners = []
        subtype_ids = self.env['mail.message.subtype'].search([('res_model', '=', 'affiliation.request')]).ids

        if receiver.users:
            for user in receiver.users:
                # for user in manager_list:
                self.activity_schedule('kg_membership.ceo_approval',
                                          user_id=user.id,
                                          note=f' The User {user.name} has approved the Affiliation Request {self.name} and request the CEO to approve the {self.name}. Please Verify and approve.')
        self.aff_manager = self.env.user
        self.write({'state': 'confirm','affiliation_manager_approve':True})

    def send_email(self):
         # Generate PDF report
        # template = self.env.ref('kg_membership.email_template_affiliation_request')
        # report_template = self.env.ref('kg_membership.affiliation_request')
        # Render the report using the appropriate template
        report = self.env['ir.actions.report']._render_qweb_pdf("kg_membership.action_report_affiliation_request",
                                                                        self.ids[0])
        # Attach the report to the email
        attachment_values = {
            'name': 'Affiliation_Request.pdf',
            'res_model': 'affiliation.request',
            'res_id': self.ids[0],

            'type': 'binary',
            'datas': base64.b64encode(report[0]),
            'mimetype': 'application/x-pdf'
        }
        attachment = self.env['ir.attachment'].create(attachment_values)

         # Prepare the message body
        message_body = f"""
             <p>Dear {self.partner_id.name},</p>
             <p>Your Affiliation Request has been approved. Please find the attached copy along with this mail.</p>
             <p>Thanking You</p>
             <p>Kind Regards,</p>
             <p>{self.ceo.name}</p>
             <p>CEO</p>
             <p>Indiaclub, Dubai</p>
         """

        message = self.env['mail.message'].create({
             'model': self._name,
             'res_id': self.id,
             'subject': 'Affiliation Request Approval',
             'body': message_body,
             'author_id': self.env.user.partner_id.id,
             'attachment_ids': [(6, 0, [attachment.id])]
         })

        # Create and send the email with the attachment
        mail = self.env['mail.mail'].sudo().create({
             'subject': 'Affiliation Request Approval',
             'email_from': 'notifications@indiaclubdubai.com',
             'email_to': self.partner_id.email,
             'body_html': message_body,
             'attachment_ids': [(6, 0, [attachment.id])]
        })
        mail.send()
        # Send the email with the report attached
        # template.attachment_ids = [(6, 0, [attachment.id])]
        # template.send_mail(self.id, force_send=True)

    def action_approve_ceo(self):
        if not self.affiliation_manager_approve:
            raise UserError(
                _("You cannot approve without Affiliation Manager Approval "))

        ceo_approval = self.env.ref('kg_membership.ceo_approval')
        activity_1 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == ceo_approval)
        not_current_user_confirm = activity_1.filtered(lambda l: l.user_id != self.env.user)

        for ccc in not_current_user_confirm:
            ccc.unlink()
        # activity_1.unlink()
        activity_2 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == ceo_approval)
        activity_2.action_done()
        self.ceo = self.env.user
        self.ceo_approve= True
        self.write({'state': 'approve'})
        self.send_email()


    def action_reject(self):
        self.write({'state': 'reject'})

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('affiliation.requests') or _('New')
        request = super(AffiliationRequest, self).create(vals)
        manager_list =[]
        receiver = self.env.ref('kg_membership.group_affiliation_manager')
        partners = []
        subtype_ids = self.env['mail.message.subtype'].search([('res_model', '=', 'affiliation.request')]).ids

        if receiver.users:
            for user in receiver.users:

            # for user in manager_list:
                request.activity_schedule('kg_membership.affiliation_manager_approval',
                                      user_id=user.id,
                                      note=f' The User {request.create_uid.name} has created the Affiliation Request {request.name}. Please Verify and approve.')


        return request

class KgClub(models.Model):
    _name = 'kg.club'

    country_id_kg = fields.Many2one('res.country.kg', string='Country', required=True)
    city_id = fields.Many2one('res.city.kg','City')
    # state_id_kg = fields.Many2one('res.country.state.kg', string='State')
    state_id_kg = fields.Many2one('res.country.state.kg', string='State', domain="[('country_id', '=', country_id_kg)]")
    name = fields.Char(string='Club Name')
    partner_id = fields.Many2one('res.partner','Contact Person')
    designation_id = fields.Many2one('job.designation','Designation')
    address = fields.Char('Address')
    street_1 = fields.Char('Street 1')
    street_2 = fields.Char('Street')
    confirm_date = fields.Date('Confirmation Date')