from odoo import _, api, fields, models
from datetime import datetime, timedelta, date
from dateutil.relativedelta import relativedelta

from odoo.exceptions import ValidationError, UserError
from odoo.tools import email_normalize


class ResPartner(models.Model):
    _inherit = 'res.partner'
    _order = "membership_no asc, id desc"
    _rec_name = 'name'


    is_member = fields.Boolean(string='Club Member', default=False,tracking=True)
    surname = fields.Char(string='Surname')
    first_name = fields.Char(string='First Name')
    gender = fields.Selection(
        [('male', 'Male'),
         ('female', 'Female'),
         ('others', 'Others'), ], string='Gender',tracking=True
    )
    office_phone = fields.Char(string='Telephone',tracking=True)
    whatsapp_no = fields.Char(string='Whatsapp No',tracking=True)
    membership_validity = fields.Date(date_format='%d/%m/%Y',tracking=True)
    membership_card_validity = fields.Date(string='Grace Expiry', compute='compute_card_validity',
                                           store=True, date_format='%d/%m/%Y',tracking=True)
    member_name = fields.Char(string='Members Name',tracking=True)
    membership_no = fields.Char(string='Membership No',tracking=True)
    photo = fields.Binary(string="Photo", compute_sudo=True, readonly=False, required=True)
    image = fields.Binary(string="Image", compute_sudo=True, readonly=False)

    membership_type_id = fields.Many2one('member.category', string='Membership Type',tracking=True)
    dependent_type = fields.Selection(string='Dependent Type', selection=[('main', 'Main Member'),
                                                                          ('dep', 'Dependent'),
                                                                          ('father', 'Father'),
                                                                          ('mother', 'Mother'),
                                                                          ('wife', 'Wife'),
                                                                          ('husband', 'Husband'),
                                                                          ('son', 'Son'),
                                                                          ('daughter', 'Daughter'),
                                                                          ('maid', 'Maid'),
                                                                          ], default='main',tracking=True)
    care_of = fields.Char(string="Care Of",tracking=True)
    dob = fields.Date(string='Birth Date', date_format='%d/%m/%Y',tracking=True)
    age = fields.Char(string='Age', compute='compute_age',tracking=True)
    job_position = fields.Char(string='Profession',tracking=True)
    marital_status = fields.Selection(string="Marital Status", selection=[('married', 'Married'), ('single', 'Single')],tracking=True)
    employed_with = fields.Char(string='Employed With',tracking=True)
    employer_id = fields.Many2one('member.employer', string='Employer',tracking=True)
    occupation_id = fields.Many2one('member.occupation', string='Occupation',tracking=True)
    profession_id = fields.Many2one('member.profession', string='Profession',tracking=True)
    industry = fields.Char(string='Industry',tracking=True)
    kg_industry_id = fields.Many2one('member.industry', string='Industry',tracking=True)
    designation = fields.Char(string='Designation',tracking=True)
    designation_id = fields.Many2one('job.designation', string='Designation',tracking=True)
    passport_no = fields.Char(string='Passport no',tracking=True)
    passport_validity = fields.Date(string='Passport Validity',tracking=True)
    visa_validity = fields.Date(string='Visa Validity',tracking=True)
    is_dependent = fields.Boolean(string='Dependent',tracking=True)
    anniversary_date = fields.Date(string='Anniversary',tracking=True)
    dependent_members = fields.One2many('member.registration.line', 'member_id', readonly=True)
    late = fields.Boolean(string="Late",tracking=True)
    # subscription_id = fields.One2many('sale.order.line', 'member_subscription_id', readonly=True,)
    subscription_ids = fields.One2many('sale.order', 'partner_id', readonly=True)
    document_ids = fields.One2many('partner.documents', 'partner_id')
    partner_doc_id = fields.Many2one('partner.documents',tracking=True)
    date_join = fields.Date(string='Date Joined',tracking=True)
    nationality = fields.Char(string='Nationality',tracking=True)
    member_nationality = fields.Many2one('res.country', string='Nationality',tracking=True)
    residence_id = fields.Char(string='Emirates ID',tracking=True)
    country_id = fields.Many2one('res.country', string='Country', ondelete='restrict',
                                 default=lambda self: self.env['res.country'].search([('code', '=', 'AE')]),tracking=True)

    # dependent_id = fields.Many2one('res.partner')
    subscription_count = fields.Integer(string='Subscriptions', compute='_subscription_count',tracking=True)
    subscription_id = fields.Many2one('sale.order',tracking=True)
    card_issue = fields.One2many('member.duplicate.card', 'partner_id', readonly=True)
    guest_type = fields.Selection([('guest', 'Guest'),
                                   ('contractor', 'Contractor')], string='Guest Type', default='guest',tracking=True)
    is_guest = fields.Boolean(string='Is Guest',tracking=True)
    is_maid = fields.Boolean(string='Maid',tracking=True)
    # marital_status = fields.Selection(string="Marital Status", selection=[('family', 'Family'), ('single', 'Single')],required=True)
    fee = fields.Float(string='Fee',tracking=True)
    status = fields.Selection([('active', 'Active'),
                               ('transfer', 'Transferred'),
                               ('sexpire', 'Inactive'),
                               ('cancel', 'Cancelled'),
                               ], string='Status',tracking=True)
    religion = fields.Selection(
        [('muslim', 'Muslim'),
         ('hindu', 'Hindu'),
         ('christian', 'Christian'), ('others', 'Others'), ], string='Religion',tracking=True)
    religion_id = fields.Many2one('member.religion', string='Religion',tracking=True)

    residence = fields.Char(string='Place of Birth',tracking=True)
    passport_history_ids = fields.Many2many(
        'passport.history',
        string='Passport Number History',
        readonly=True,tracking=True
    )
    proposed_id = fields.Many2one('res.partner', string='Proposed by. Name',tracking=True)
    # display_name = fields.Char(compute='_compute_display_name', store=False)
    # display_name = fields.Char(compute='_compute_display_name', recursive=True, store=True, index=True)

    card_print = fields.Text(string="Card Details",tracking=True)
    card_printed = fields.Boolean(string="Card Printed",tracking=True)
    card_printed_date = fields.Date(string="Card Printed Date",tracking=True)
    is_mnc = fields.Boolean(string="MNC Subscription",tracking=True)
    transfer_history_ids = fields.One2many('transfer.history', 'parent_id', string="Transfer History",tracking=True)
    residence_location_id = fields.Many2one('residence.location', string="Residence in India",tracking=True)
    residence_location = fields.Char(string="Residence in India",tracking=True)
    user_check = fields.Boolean(string="check field", compute='get_user',tracking=True)
    card_number = fields.Char(string='Card Number',tracking=True)
    status_update_date = fields.Datetime(string='Status Update Date')


    @api.constrains('status')
    def status_update_date_update(self):
        """ Function to update the status updation date """
        for rec in self:
            rec.write({
                'status_update_date': datetime.now(),
            })

    def write(self, vals):
        res = super().write(vals)

        membership_type_id = vals.get('membership_type_id')
        if membership_type_id:
            category = self.env['member.category'].browse(membership_type_id)
            if category.is_single:
                for child in self.child_ids:
                    if child.status == 'active':
                        child.write({'status': 'sexpire', 'membership_validity': date.today()})

        return res

    @api.depends('user_check')
    def get_user(self):
        res_user = self.env['res.users'].search([('id', '=', self._uid)])
        if res_user.has_group('kg_membership.group_receptionist') and not res_user.has_group(
                'kg_membership.group_manager'):
            self.user_check = True
        else:
            self.user_check = False


    @api.onchange('passport_no')
    def onchange_passport_no(self):
        if self.passport_no and self.passport_no != self._origin.passport_no:
            self.create_passport_history(self._origin.passport_no)

    def create_passport_history(self, old_passport_no):
        history = self.env['passport.history'].sudo().search([
            ('partner_id', '=', self._origin.id),
            ('passport_no', '=', old_passport_no)
        ])

        if not history:
            history_vals = {
                'partner_id': self._origin.id,
                'passport_no': old_passport_no,
                'date_updated': date.today()
            }
            self.env['passport.history'].sudo().create(history_vals)

    def action_view_passport_history(self):
        self.ensure_one()
        return {
            'name': ' Passport History',
            'domain': [('partner_id', '=', self.id)],
            'view_mode': 'tree,form',
            'res_model': 'passport.history',
            'type': 'ir.actions.act_window',
            'context': {'create': False, 'default_partner_id': self.id
                        }
        }

    @api.onchange('dob')
    def _constrains_dob(self):
        if self.dob:
            for rec in self:
                if rec.dob > date.today():
                    raise ValidationError(_('Date of Birth  should not be greater than today date'))

    @api.onchange('visa_validity')
    def _constrains_visa_validity(self):
        if self.visa_validity:
            for rec in self:
                if rec.visa_validity < date.today():
                    raise ValidationError(_('Visa Validity Date Must Be Greater Than Today Date'))

    @api.onchange( 'passport_validity')
    def _constrains_validation(self):
        if self.passport_validity:
            for rec in self:
                if rec.passport_validity < date.today():
                    raise ValidationError(_('Passport Validity Date Must Be Greater Than Today Date'))

    @api.depends('dob')
    def compute_age(self):
        for line in self:
            if line.dob:
                if line.dob < date.today():
                    dob = str(line.dob)
                    today = str(datetime.today().date())
                    d1 = datetime.strptime(dob, '%Y-%m-%d')
                    d2 = datetime.strptime(today, '%Y-%m-%d')
                    delta = relativedelta(d2, d1)
                    line.age = str(delta.years) + ' Year ' + str(delta.months) + ' month(s) ' + str(
                        delta.days) + ' days'
            else:
                line.age = ''

    def name_get(self):
        res = []
        for partner in self:
            if partner.name and partner.membership_no:

                name = partner.name + ' ' + '[ ' + partner.membership_no + ']'
                res.append((partner.id, name))
            else:
                res.append((partner.id, partner.name))

        return res

    @api.model
    def name_search(self, name='', args=None, operator='ilike', limit=100):
        if args is None:
            args = []
        domain = ['|', ('name', operator, name), ('membership_no', operator, name)]
        partners = self.search(domain + args, limit=limit)
        print("partnerspartners",partners)
        return partners.name_get()

    def _subscription_count(self):
        all_partners = self.with_context(active_test=False).search([('id', 'child_of', self.ids)])
        all_partners.read(['parent_id'])

        subscription_data = self.env['sale.order']._read_group(
            domain=[('partner_id', 'in', all_partners.ids), ('is_subscription', '=', 'True')],
            fields=['partner_id'], groupby=['partner_id']
        )

        self.subscription_count = 0
        for group in subscription_data:
            partner = self.browse(group['partner_id'][0])
            while partner:
                if partner in self:
                    partner.subscription_count += group['partner_id_count']
                partner = partner.parent_id

    def _send_email_pswd_reset(self, partner):
        """ send notification email to a new portal user """

        # determine subject and body in the portal user's language
        template = self.env.ref('kg_membership.mail_template_data_portal_welcome_kg')
        if not template:
            raise UserError(_('The template "Portal: new user" not found for sending email to the portal user.'))

        lang = partner.user_id.sudo().lang
        # partner = self.user_id.sudo().partner

        portal_url = partner.with_context(signup_force_type_in_url='', lang=lang)._get_signup_url_for_action()[
            partner.id]
        partner.signup_prepare()

        template.with_context(dbname=self._cr.dbname, portal_url=portal_url, lang=lang).send_mail(partner.id,
                                                                                                  force_send=True)

        return True

    def action_password_send(self):
        active_ids = self.env.context['active_ids']
        partners = self.sudo().env['res.partner'].browse(active_ids)
        portal_group = self.env.ref('base.group_portal')
        for partner in partners:
            user_partner = self.env['res.users'].search([('partner_id', '=', partner.id)])
            if user_partner.has_group('base.group_portal'):
                raise UserError(_('The member "%s" already has the portal access.', partner.name))

            group_portal = self.env.ref('base.group_portal')
            group_public = self.env.ref('base.group_public')

            # self._update_partner_email()
            user_sudo = partner.user_id.sudo()

            if not user_sudo:
                # create a user if necessary and make sure it is in the portal group
                company = partner.company_id or self.env.company
                # user_sudo = self.sudo().with_company(company.id)
                user_sudo = self.sudo().env['res.users'].with_context(
                    no_reset_password=True)._create_user_from_template({
                    'email': email_normalize(partner.email),
                    'login': email_normalize(partner.email),
                    'partner_id': partner.id,
                    'company_id': self.env.company.id,
                    'company_ids': [(6, 0, self.env.company.ids)],
                })

            if not user_sudo.active:
                user_sudo.write({'active': True, 'groups_id': [(4, group_portal.id), (3, group_public.id)]})
                # prepare for the signup process
                user_sudo.partner_id.signup_prepare()

            self.with_context(active_test=True)._send_email_pswd_reset(partner)

    def action_password_send_registration(self):

        user_partner = self.env['res.users'].search([('partner_id', '=', self.id)])

        if user_partner.has_group('base.group_portal'):
            raise UserError(_('The partner "%s" already has the portal access.', self.name))

        group_portal = self.env.ref('base.group_portal')
        group_public = self.env.ref('base.group_public')

        # self._update_partner_email()
        user_sudo = self.user_id.sudo()

        if not user_sudo:
            # create a user if necessary and make sure it is in the portal group
            company = self.company_id or self.env.company
            # user_sudo = self.sudo().with_company(company.id)
            user_sudo = self.sudo().env['res.users'].with_context(no_reset_password=True)._create_user_from_template({
                'email': email_normalize(self.email),
                'login': email_normalize(self.email),
                'partner_id': self.id,
                'company_id': self.env.company.id,
                'company_ids': [(6, 0, self.env.company.ids)],
            })

        if not user_sudo.active:
            user_sudo.write({'active': True, 'groups_id': [(4, group_portal.id), (3, group_public.id)]})
            # prepare for the signup process
            user_sudo.partner_id.signup_prepare()

        self.with_context(active_test=True)._send_email_pswd_reset(self)



    def action_cancel(self):
        cancellation = self.env['membership.cancellation'].create({
            'partner_id': self.id,
            'line_ids': False,
            'member_type': self.membership_type_id.id,
            'membership_no': self.membership_no,
            'date_joined': self.date_join,
            'date_expiry': self.membership_validity,
            # Initialize with empty lines
        })

        for child in self.child_ids:
            line_vals = {
                'member_name': child.name,
                'sur_name': child.surname,
                'membership_num': child.membership_no,
                'dependent_type': child.dependent_type,
            }
            cancellation.line_ids = [(0, 0, line_vals)]  # Append a new line

        return {
            'name': 'Membership Cancellation Form',
            'type': 'ir.actions.act_window',
            'res_model': 'membership.cancellation',
            'view_mode': 'form',
            'target': 'current',
            'res_id': cancellation.id,
            'context': {
                'default_partner_id': self.id,
                'default_line_ids': [(6, 0, cancellation.line_ids.ids)],
            },
        }

    def action_view_cancellation(self):
        return {
            'name': ' Membership Cancellation',
            'domain': [('partner_id', '=', self.id), ('state', 'in', ['confirm', 'paid'])],
            'view_mode': 'tree,form',
            'res_model': 'membership.cancellation',
            'type': 'ir.actions.act_window',
            'context': {'create': False,
                        }
        }

    def get_subscription(self):
        sale = self.env['sale.order'].search([('partner_id', '=', self.id)])
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Subscription',
            'view_mode': 'form',
            'res_model': 'sale.order',
            'res_id': sale.id,
            'views': [(False, 'form')],
            # 'domain': [('id', '=', self.subscription_id)],
            'context': "{'create': False}"
        }

    def get_sale_order(self):
        sales = self.env['sale.order'].search([('partner_id', '=', self.id)])
        return {
            'type': 'ir.actions.act_window',
            'name': 'Sale Order',
            'res_model': 'sale.order',
            # 'res_id': sale.id,
            'domain': [('id', 'in', sales.ids)],
            'view_mode': 'tree,form',
            'context': "{'create': False}"
        }

    def get_payments(self):
        sale = self.env['sale.order'].search([('partner_id', '=', self.id)])
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Payment',
            'view_mode': 'form',
            'res_model': 'account.payment',
            'res_id': sale.payment_id.id,
            'views': [(False, 'form')],
            # 'domain': [('id', '=', self.subscription_id)],
            'context': "{'create': False}"
        }

    def cron_membership_conversion(self):
        dependent_records = self.search(
            [('dependent_type', 'in', ['son', 'daughter']), ('membership_type_id', '!=', 'DEPENDENT ADULT')])
        today = datetime.today().date()

        for dependent in dependent_records:
            birth_date = dependent.dob
            age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))

            if age >= 21:
                category = dependent.membership_type_id.id
                membership_no = dependent.membership_no
                existing_rec = self.env['membership.conversion'].search(
                    [('partner_id', '=', dependent.id), ('membership_no', '=', dependent.membership_no)])
                if not existing_rec:
                    mem_cat = self.env['membership.conversion'].create({
                        'partner_id': dependent.id,
                        'membership_category': category,
                        'membership_no': membership_no,
                    })

    def _cron_membership_renewal(self):
        template_download_id = self.env.ref("kg_membership.email_template_renewal")
        date_today = datetime.today().date()
        # last_date = date_today + timedelta(months=1)
        # last_date = end_date - relativedelta(months=1)
        data = self.env['res.partner'].search([])
        for line in data:
            end_date = line.membership_validity
            if end_date:
                last_date = end_date - relativedelta(months=1)
                if date_today == last_date:
                    msg = '<p>Dear ' + str(line.name) + ',</p><br/>'
                    msg += 'Renew your Membership before ' + str(end_date) + '<br/><br/>'
                    msg += '<br/><p style=font-size:10px;color:#dee2e6>This is an automated email from odoo ERP</p>'
                    email_values = {'email_to': str(line.email), 'body_html': msg, }
                    mail = line.env['mail.template'].browse(template_download_id.id).send_mail(line.id,
                                                                                               email_values=email_values,
                                                                                               force_send=True)
                    msg = _("Renew your Membership before %s") % end_date
                    line.message_post(body=msg)

    @api.depends('membership_validity')
    def compute_card_validity(self):
        grace_day = self.env['ir.config_parameter'].sudo().get_param('grace_days')
        for record in self:
            if record.membership_validity:
                record.membership_card_validity = record.membership_validity + timedelta(days=int(grace_day))
            # sale_data = record.env['sale.order'].search([])
            # for data in sale_data:
            date_today = datetime.today().date()
            if date_today == record.membership_card_validity:
                # data.write({'state': 'cancel'})
                user = self.env['res.users'].search(
                    [('partner_id', '=', record.id), ('active', '=', True)], limit=1)
                if user:
                    user.active = False
                record.write({'status': 'sexpire'})
                dependent = record.child_ids
                for dependents in dependent:
                    dependents.write({'status': 'sexpire'})

    def renew_membership(self):
        print("renew")

    def membership_card_print(self):
        print("membership_card_print")

    def get_documents(self):
        doc = self.env['partner.documents'].search([('partner_id', '=', self.id)])

        if len(doc) == 1:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Partner Documents',
                'view_mode': 'form',
                'res_model': 'partner.documents',
                'res_id': doc.id,
                'views': [(False, 'form')],
                # 'domain': [('partner_id', '=', self.id)],
                # 'context': "{'create': False}"
            }
        else:
            for data in doc:
                return {
                    'type': 'ir.actions.act_window',
                    'name': 'Partner Documents',
                    'view_mode': 'tree,form',
                    'res_model': 'partner.documents',
                    'res_id': data.id,
                    # 'views': [(False, 'tree')],
                    'domain': [('partner_id', '=', self.id)],
                    'context': "{'create': False}"
                }

    def cron_to_members_inactive(self):
        """Running cron to deactivate inactive members..."""

        today = datetime.today().date()
        current_year = today.year
        SaleOrder = self.env['sale.order']

        excluded_category_names = [
            'HONORARY MEMBER - SINGLE',
            'HONORARY MEMBER - FAMILY',
            'HONORARY LIFE MEMBER - SINGLE',
            'HONORARY LIFE MEMBER - FAMILY',
            'LIFE MEMBER - SINGLE',
            'LIFE MEMBER - FAMILY'
        ]

        excluded_categories = self.env['member.category'].search([
            ('name', 'in', excluded_category_names)
        ])
        excluded_category_ids = excluded_categories.ids

        partners = self.search([
            ('status', '=', 'active'),
            ('membership_card_validity', '<', today),
            ('membership_type_id', 'not in', excluded_category_ids),
        ])

        for partner in partners:
            sale_orders = SaleOrder.search([
                ('partner_id', '=', partner.id),
                ('date_order', '>=', f'{current_year}-01-01'),
                ('date_order', '<=', f'{current_year}-12-31'),
                ('state', 'in', ['sale', 'done']),
                ('renewal_id','!=', False
                )
            ])

            if not sale_orders:
                partner.status = 'sexpire'
                partner.is_mnc = False
                for child in partner.child_ids:
                    child.status = 'sexpire'
                    partner.is_mnc = False
                continue

            has_paid_renewal = any(
                order.invoice_ids and all(inv.payment_state == 'paid' for inv in order.invoice_ids)
                for order in sale_orders
            )
            if not has_paid_renewal:
                partner.status = 'sexpire'
                partner.is_mnc = False
                for child in partner.child_ids:
                    child.status = 'sexpire'
                    partner.is_mnc = False

    def send_membership_renewal_notifications(self):
        today = fields.Date.today()
        one_month_later = today + timedelta(days=30)
        print(one_month_later,'one_month_later')

        # Search for partners with a membership_validity date within the next 30 days
        partners_to_notify = self.env['res.partner'].search([
            ('membership_validity', '=', one_month_later)
        ])

        for partner in partners_to_notify:
            # Create the notification
            self.env['kg.notification'].create({
                'name': f"Membership Expiration Reminder",
                'type': 'user_noti',
                'description': f"Dear {partner.name},\n\nYour membership (No. {partner.membership_no}) is set to expire in one month on {partner.membership_validity}. Please renew it before the expiration date to continue enjoying our services.",
                'state': 'un_read',
                'member_id': partner.id,
            })


        # for rec in records:
        #     if rec.membership_validity and rec.membership_validity < target_date:
        #         rec.write({'status': 'sexpire'})



class PassportHistory(models.Model):
    _name = 'passport.history'

    partner_id = fields.Many2one('res.partner', string='Partner')
    passport_no = fields.Char(string='Passport Number')
    date_updated = fields.Date(string='Date Updated')


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    membership_no = fields.Char(string='Membership No')
    invoice_id = fields.Many2one('account.move', string='Invoice')
