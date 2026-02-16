import base64
import uuid

from dateutil.relativedelta import relativedelta
from werkzeug import urls

from odoo import _, api, fields, models
from datetime import datetime, timedelta, date
import re
from odoo.exceptions import ValidationError, UserError
from ast import literal_eval
from odoo.tools.misc import format_date, formatLang

import io
from PIL import Image
from odoo.addons.payment import utils as payment_utils


class MemberRegistration(models.Model):
    _name = 'member.registration'
    _description = 'Member Registration'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'member_id'

    name = fields.Char(string='Reference', copy=False,
                       readonly=True, index=True, default=lambda self: _('New'))
    member_name = fields.Char(string='Members Name', required=True)
    member_id = fields.Many2one('res.partner')
    street = fields.Char()
    street2 = fields.Char()
    zip = fields.Char()
    city = fields.Char()
    state_id = fields.Many2one('res.country.state', domain="[('country_id', '=?', country_id)]")
    country_id = fields.Many2one('res.country',
                                 default=lambda self: self.env['res.country'].search([('code', '=', 'AE')]))
    user_id = fields.Many2one('res.users', default=lambda self: self.env.user)
    subscript_id = fields.Many2one('sale.order')
    sale_id = fields.Many2one('sale.order')
    line_ids = fields.One2many('member.registration.line', 'registration_id')
    address = fields.Char(string='Address')
    date_joining = fields.Date(string='Date of Joining', date_format='%d/%m/%Y', default=date.today())
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)

    tel_no = fields.Char('Tel.No', required=True, default="+971")
    card_expiry = fields.Date(string='Card expiry', default=lambda self: self._default_date(), date_format='%d/%m/%Y')
    email = fields.Char('Email Id', required=True)
    display_name = fields.Char(string='Name', compute='compute_fullname')
    membership_no = fields.Char(string='Membership No')
    proposed_id = fields.Many2one('res.partner', string='Proposed by. Name')
    proposed_by_membership_no = fields.Char(string='Membership No')
    member_since = fields.Datetime(string='Member Since', date_format='%d/%m/%Y')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('ceo', 'CEO'),
        ('vice', 'Vice Chairman'),
        ('chairman', 'Chairman'),
        ('done', 'Done'),
        ('reject', 'Rejected')
    ], string="Status", required=True, tracking=True, default='draft')
    membership_type = fields.Many2one('member.category', string='Membership Type')
    marital_status = fields.Selection(string="Marital Status", selection=[('married', 'Married'), ('single', 'Single')])
    dependent_parents = fields.Selection(string="Dependent Parent", selection=[('f', 'Father'), ('m', 'Mother')])
    residence = fields.Char(string='Place of Birth')
    residence_location_id = fields.Many2one('residence.location',string="Residence in India")
    residence_location = fields.Char(string="Residence in India")

    corporate_action_type = fields.Selection([('add', 'Add New'), ('replace', 'Replace Existing')],
                                             string="Corporate Action")
    replace_member_id = fields.Many2one('res.partner', string="Replace Member")

    first_name = fields.Char(string='Members Name')
    surname = fields.Char(string='Surname')
    gender = fields.Selection(
        [('male', 'Male'),
         ('female', 'Female'),
         ('others', 'Others'), ], string='Gender'
    )

    member_dependent_name = fields.Char(string="Name")
    nationality = fields.Many2one('res.country', string='Nationality')
    dob = fields.Date(string='Date of Birth', required=True, date_format='%d/%m/%Y')
    religion = fields.Selection(
        [('muslim', 'Muslim'),
         ('hindu', 'Hindu'),
         ('christian', 'Christian'), ('others', 'Others'), ], string='Religion'
    )
    religion_id = fields.Many2one('member.religion', string='Religion')
    occupation = fields.Char(string='Occupation')
    occupation_id = fields.Many2one('member.occupation', string='Occupation')
    occupations = fields.Many2one('member.occupation', string='Occupation')
    profession = fields.Char(string='Profession')
    professions = fields.Many2one('member.profession', string='Profession')
    employed_with = fields.Char(string='Employed With')
    employer_id = fields.Many2one('member.employer', string='Employer')
    industry = fields.Char(string='Industry')
    kg_industry_id = fields.Many2one('member.industry', string='Industry')
    designation = fields.Char(string='Designation')
    designation_id = fields.Many2one('job.designation', string='Designation')
    passport_no = fields.Char(string='Passport no')
    passport_validity = fields.Date(string='Passport Validity', required=True, date_format='%d/%m/%Y')
    visa_validity = fields.Date(string='Visa Validity', required=True, date_format='%d/%m/%Y')
    emirates_id = fields.Char(string='Emirates id', required=True)
    member_subscription_id = fields.Many2one('res.partner')
    age = fields.Char(string='Age', compute='compute_age', store=True, readonly=True)
    age_year = fields.Char(compute='compute_age', store=True)

    total_fee = fields.Float(string='Total', compute='compute_total', store=True)

    hide = fields.Boolean(string='Hide', compute="_compute_hide")

    parent_id = fields.Many2one('member.registration')
    child_ids = fields.One2many('member.registration', 'parent_id')
    photo = fields.Binary(string="Member Photo", compute_sudo=True, readonly=False, required=True)
    amount = fields.Float(string='Amount')
    date = fields.Date(string="Date", required=True, default=fields.Date.context_today, date_format='%d/%m/%Y')
    move_id = fields.Many2one('account.move')
    doc_line_ids = fields.One2many('member.registration.doc.line', 'registration_doc_id')
    total = fields.Float(string='Total', compute='dependent_charge_total', store=True)
    chairman_approved = fields.Boolean(string='Chairman Approved')
    is_submit = fields.Boolean(string='Submit')
    anniversary_date = fields.Date(string='Anniversary', date_format='%d/%m/%Y')
    dependent_type = fields.Selection(string='Dependent Type',
                                      selection=[('main', 'Main Member'), ('dep', 'Dependent')], default='main')
    whatsapp_no = fields.Char('Whatsapp No')
    country_code = fields.Selection([
        ('+91', '+91 (India)'),
        ('+971', '+971 (United Arab Emirates)'),
        ('+974', '+974 (Qatar)'),
        ('+965', '+965 (Kuwait)'),
        ('+966', '+966 (Saudi Arabia)'),
        ('+1', '+1 (United States)'),
        ('+44', '+44 (United Kingdom)'),
        ('+61', '+61 (Australia)'),
        ('+86', '+86 (China)'),
        ('+81', '+81 (Japan)'),
        ('+33', '+33 (France)'),
        ('+49', '+49 (Germany)'),
        # Add more options for other country codes
    ], string='Country Code')
    telephone = fields.Char(string='Whatsapp No', compute='_compute_combined_tel_no', store=True)
    corporate_id = fields.Many2one('res.partner', 'Corporate')
    employer_partner_id = fields.Many2one('res.partner', "Employer")
    care_of = fields.Char( string="Care Of")

    user_check = fields.Boolean(string="check field", compute='get_user')

    @api.depends('user_check')
    def get_user(self):
        res_user = self.env['res.users'].search([('id', '=', self._uid)])
        if res_user.has_group('kg_membership.group_receptionist') and not res_user.has_group('kg_membership.group_manager'):
            self.user_check = True
        else:
            self.user_check = False


    @api.onchange('corporate_id')
    def onchange_parent_product(self):
        if not self.corporate_id:
            return {'domain': {'employer_partner_id': []}}

        return {'domain': {'employer_partner_id': [
            ('id', 'in', self.corporate_id.child_ids.ids),
        ]}}

    @api.depends('country_code', 'whatsapp_no')
    def _compute_combined_tel_no(self):
        for record in self:
            if record.country_code and record.whatsapp_no:
                record.telephone = record.country_code + record.whatsapp_no

    def compute_fullname(self):
        for member in self:
            if member.member_name and member.surname:
                member.display_name = member.member_name + ' ' + member.surname
            else:
                member.display_name = member.member_name

    @api.model
    def check_name(self, partner, sur_name):
        if partner and sur_name:
            name_id = self.env['member.registration'].search(
                [('member_name', '=', partner), ('surname', '=', sur_name)])
            # return len(name_id)
            if name_id:
                return True
            else:
                return False

    def _default_date(self):
        today = datetime.today()
        if today.month <= 3:
            return datetime(today.year, 3, 31).date()
        else:
            return datetime(today.year + 1, 3, 31).date()

    @api.depends('line_ids.fee')
    def dependent_charge_total(self):
        total = 0.0
        for line in self.line_ids:
            total += line.fee
            self.total = total

    @api.model
    def check_passport_no(self, pp_no):
        if pp_no:
            pp_id = self.env['member.registration'].search([('passport_no', '=', pp_no)])
            if pp_id:
                return True
            else:
                return False

    @api.model
    def check_emirates_id(self, e_id):
        if e_id:
            pp_id = self.env['member.registration'].search([('emirates_id', '=', e_id)])
            if pp_id:
                return True
            else:
                return False

    @api.model
    def check_country_website(self, mem_type):
        if mem_type:
            member_type = self.env['member.category'].search([('id', '=', mem_type)])
            if member_type.name == 'Country':
                company = self.env.user.company_id
                member_country = self.country_id.name
                company_country = company.country_id.name
                if company_country != member_country:
                    return True
                else:
                    return False

    @api.model
    def check_state_website(self, country):
        if country:
            member_country = self.env['res.country.state'].search([('country_id', '=', int(country))])
            mem_country = []
            for countri in member_country:
                # mem_country.append(countri.name)
                mem_country.append(countri.name)
            return mem_country

    @api.model
    def check_mandatory(self, doc_type):
        if doc_type:
            dep = self.env['kg.document.types'].browse(int(doc_type))
            return dep.is_expiry

    # @api.constrains('member_name')
    # def _constrains_name(self):
    #     for rec in self:
    #         if rec.member_name:
    #             name_id = self.env['member.registration'].search([('member_name', '=', rec.member_name),('surname', '=', rec.surname)])
    #             if len(name_id) > 1:
    #                 raise UserError(_('Name already exists!'))

    @api.constrains('emirates_id', 'passport_no', 'member_name')
    def _constrains_check(self):
        for rec in self:
            if rec.emirates_id:
                em_id = self.env['member.registration'].search(
                    [('emirates_id', '=', rec.emirates_id)])
                if len(em_id) > 1:
                    raise UserError(_('Emirates ID already exists!'))
            if rec.passport_no:
                pp_id = self.env['member.registration'].search(
                    [('passport_no', '=', rec.passport_no)])
                if len(pp_id) > 1:
                    raise UserError(_('Passport Number already exists!'))
            if rec.member_name:
                name_id = self.env['member.registration'].search(
                    [('member_name', '=', rec.member_name), ('surname', '=', rec.surname)])
                if len(name_id) > 1:
                    raise UserError(_('Name already exists!'))

    # _sql_constraints = [
    #     ('emirates_id_unique', 'unique (emirates_id)', 'Name must be unique.')
    # ]

    # @api.onchange('passport_validity','visa_validity','dob','card_expiry')
    # def _constrains_date(self):
    #     if self.passport_validity:
    #         for rec in self:
    #             if rec.passport_validity < date.today():
    #                 raise ValidationError(_('Passport Validity Date Must Be Greater Than Today Date'))
    #     if self.visa_validity:
    #         for rec in self:
    #             if rec.visa_validity < date.today():
    #                 raise ValidationError(_('Visa Validity Date Must Be Greater Than Today Date'))
    #     if self.dob:
    #         for rec in self:
    #             if rec.dob > date.today():
    #                 raise ValidationError(_('Date of Birth  should not be greater than today date'))
    #     if self.card_expiry:
    #         for rec in self:
    #             if rec.card_expiry < date.today():
    #                 raise UserError(_('Card Expiry Date Must Be Greater Than Today Date'))

    @api.onchange('visa_validity')
    def _constrains_visa_validity(self):
        if self.visa_validity:
            for rec in self:
                if rec.visa_validity < date.today():
                    raise ValidationError(_('Visa Validity Date Must Be Greater Than Today Date'))

    @api.onchange('dob')
    def _constrains_dob(self):
        if self.dob:
            for rec in self:
                if rec.dob > date.today():
                    raise ValidationError(_('Date of Birth  should not be greater than today date'))

    @api.onchange('card_expiry')
    def _constrains_card_expiry(self):
        if self.card_expiry:
            for rec in self:
                if rec.card_expiry < date.today():
                    raise ValidationError(_('Card Expiry Date Must Be Greater Than Today Date'))


    @api.onchange('passport_validity')
    def _constrains_passport_validity(self):
        if self.passport_validity:
            for rec in self:
                if rec.passport_validity < date.today():
                    raise ValidationError(_('Passport Validity Date Must Be Greater Than Today Date'))

    @api.onchange('email')
    def validate_mail(self):
        if self.email:
            match = re.match('^[_a-z0-9-]+(\.[_a-z0-9-]+)*@[a-z0-9-]+(\.[a-z0-9-]+)*(\.[a-z]{2,4})$', self.email)
            if match == None:
                raise ValidationError('Not a valid E-mail ID')

    @api.constrains('tel_no')
    def _check_phone_number(self):
        for rec in self:
            if rec.tel_no:
                phone = rec.tel_no
                if not re.match(r'^\+971\d{9}$', phone):
                    raise ValidationError(
                        "Invalid phone number format. The phone number must start with '+971' and contain 9 digits after the prefix.")

    @api.onchange('membership_type')
    def onchange_country_membership(self):
        if self.membership_type.name == 'Country':
            company = self.env.user.company_id
            member_country = self.country_id.name
            company_country = company.country_id.name
            if member_country != company_country:
                raise ValidationError(
                    "Not allowed to create Country Membership,country does not match the companys country")
            # else:
            #     return "The customer's country does not match the company's country."

    @api.depends('membership_type')
    def _compute_hide(self):
        if self.membership_type.name == 'Life':
            self.hide = True
            self.card_expiry = False
        else:
            self.hide = False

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
                    line.age_year = delta.years

                    line.age = str(delta.years) + 'Year ' + str(delta.months) + 'month(s) ' + str(delta.days) + 'days'

    @api.depends('line_ids.fee')
    def compute_total(self):
        for line in self:
            # x =sum(line.line_ids.mapped('fee'))
            line.total_fee = sum(line.line_ids.mapped('fee'))

    def _submit_after_wizard(self):
        for i in self:
            existing_partner = self.env['res.partner'].search([
                ('email', '=', i.email),
                ('id', '!=', i.id)
            ],limit=1)

            existing_user = self.env['res.users'].search([
                ('login', '=', i.email),
                ('partner_id', '!=', i.id)
            ],limit=1)

            if existing_partner or existing_user:
                raise ValidationError(
                    'This email is already associated with another member or user. Please enter a different email address.')
            if not i.membership_type:
                raise ValidationError('Please Enter Membership Type.')
            if i.line_ids:
                if not i.line_ids.membership_type_id:
                    raise ValidationError('Please Enter Membership Type for dependents.')

        receiver = self.env.ref('kg_membership.group_ceo')
        partners = []
        subtype_ids = self.env['mail.message.subtype'].search([('res_model', '=', 'member.registration')]).ids
        if receiver.users:
            for user in receiver.users:
                self.message_subscribe(partner_ids=[user.partner_id.id], subtype_ids=subtype_ids)
                partners.append(user.partner_id.id)
                body = _(u'Dear ' + user.name + '. Please check and approve the membership.')
            self.message_post(body=body, partner_ids=partners)

        record = self.env['res.partner'].create({
            'name': str(self.member_name) + ' ' + str(self.surname) if self.surname else str(self.member_name),
            'street': self.street,
            'street2': self.street2,
            'city': self.city,
            'state_id': self.state_id.id,
            'zip': self.zip,
            'country_id': self.country_id.id,
            'corporate_id': self.corporate_id.id,
            # 'free_member': True,
            # 'membership_no': sequence,
            'member_name': self.member_name,
            'marital_status': self.marital_status,
            'email': self.email,
            'phone': self.tel_no,
            'whatsapp_no': self.telephone,
            'membership_type_id': self.membership_type.id,
            # 'dependent_members': member_vals,
            'membership_validity': self.card_expiry,
            'gender': self.gender,
            'date_join': self.date_joining,
            'residence_id': self.emirates_id,
            'employer_id': self.employer_id.id,
            'employed_with': self.employed_with,
            'kg_industry_id': self.kg_industry_id.id,
            'profession_id': self.professions.id,
            'designation': self.designation,
            'designation_id': self.designation_id.id,
            'occupation_id': self.occupation_id.id,
            'passport_no': self.passport_no,
            'passport_validity': self.passport_validity,
            'visa_validity': self.visa_validity,
            'age': self.age,
            'dob': self.dob,
            'religion_id': self.religion_id.id,
            'residence': self.residence,
            'image_1920': self.photo,
            'member_nationality': self.nationality.id,
            'subscription_id': self.subscript_id.id,
            'company_id': self.env.company.id,
            'proposed_id': self.proposed_id.id,
            'care_of':self.care_of,
            'residence_location':self.residence_location,
        })
        member_vals = []

        for line in self.line_ids:
            dependents = line.env['res.partner'].create({
                'parent_id': record.id,
                'name': str(line.firstname) + ' ' + str(line.sur_name) if line.sur_name else str(line.firstname),
                'first_name': line.firstname,
                # 'surname': line.sur_name,
                'phone': line.tel_no,
                'whatsapp_no': line.telephone,
                'membership_type_id': line.membership_type_id.id,
                'dob': line.dob,
                'email': line.email,
                'age': line.age,
                'image_1920': line.image,
                # 'image': line.image,
                'membership_validity': line.card_expiry,
                'marital_status': line.marital_status,
                # 'free_member': True,
                'dependent_type': line.dependent_type,
                'employer_id': line.employer_id.id,
                'employed_with': line.employed_with,
                'kg_industry_id': line.kg_industry_id.id,
                'profession_id': line.profession_id.id,
                'designation_id': line.designation_id.id,
                'designation': line.designation,
                'occupation_id': line.occupation_id.id,
                'passport_no': line.passport_no,
                'passport_validity': line.passport_validity,
                'visa_validity': line.visa_validity,
                'residence_id': line.emirates_id,
                'street': self.street,
                'street2': self.street2,
                'city': self.city,
                'state_id': self.state_id.id,
                'zip': self.zip,
                'country_id': self.country_id.id,
                'gender': line.gender,
                'nationality': line.nationality,
                'date_join': self.date_joining,

                # 'fee': line.fee

            })
            line.dependent_id = dependents.id

            # member_vals.append(
            #     (0, 0, {
            #         # 'member_id':line.registration_id.id,
            #         'dependent_id': dependents.id,
            #         'firstname': line.firstname,
            #         'sur_name': line.sur_name,
            #         'dob': line.dob,
            #         'age': line.age,
            #         'image': line.image,
            #         'fee': line.fee,
            #         # 'membership_no': line_sequence,
            #         'dependent_type': line.dependent_type,
            #         'is_dependent': True,
            #     }),
            # )
            # record.write({'dependent_members': member_vals})

        ####create sale order subscription######
        # product = self.env.ref('kg_membership.product_template_subscription_4')
        # product = self.membership_type.product_id
        product_id = self.membership_type.prod_id
        deposit_prod_id = self.env['ir.config_parameter'].sudo().get_param('deposit_id', default=False)
        entry_prod_id = self.env['ir.config_parameter'].sudo().get_param('entry_fee_id', default=False)
        deposit_product = self.env['product.product'].browse(int(deposit_prod_id))
        entry_product = self.env['product.product'].browse(int(entry_prod_id))

        extra_charge_prod = self.env['ir.config_parameter'].sudo().get_param('extra_charge_ids', default=False)
        extra_charge_product = self.env['product.product'].browse(literal_eval(extra_charge_prod))

        entrance_product = self.membership_type.entrance_fee_prod
        refundable_product = self.membership_type.refundable_deposit_prod
        annual_product = self.membership_type.annual_subs_prod
        maid_product = self.membership_type.maid_prod
        other_product = self.membership_type.other_prod
        if int(self.age_year) > 60:
            sale_order_vals = [

                (0, 0, {
                    'name': product_id.name,
                    'product_id': product_id.id,
                    # 'display_type':'product',
                    'product_uom_qty': 1,
                    'product_uom': product_id.uom_id.id,
                    'price_unit': (product_id.lst_price) / 2,
                }
                 ), ]

        else:
            sale_order_vals = [

                (0, 0, {
                    'name': product_id.name,
                    'product_id': product_id.id,
                    # 'display_type':'product',
                    'product_uom_qty': 1,
                    'product_uom': product_id.uom_id.id,
                    'price_unit': product_id.lst_price,
                }
                 ), ]
        if deposit_product:
            sale_order_vals.append((0, 0, {
                'name': deposit_product.name,
                'product_id': deposit_product.id,
                # 'display_type':'product',
                'product_uom_qty': 1,
                'product_uom': deposit_product.uom_id.id,
                'price_unit': deposit_product.lst_price,
            }
                                    )),
        if entrance_product:
            sale_order_vals.append((0, 0, {
                'name': entrance_product.name,
                'product_id': entrance_product.id,
                # 'display_type':'product',
                'product_uom_qty': 1,
                'product_uom': entrance_product.uom_id.id,
                'price_unit': entrance_product.lst_price,
            }
                                    )),
        if annual_product:
            sale_order_vals.append((0, 0, {
                'name': annual_product.name,
                'product_id': annual_product.id,
                # 'display_type':'product',
                'product_uom_qty': 1,
                'product_uom': annual_product.uom_id.id,
                'price_unit': annual_product.lst_price,
            }
                                    )),
        if refundable_product:
            sale_order_vals.append((0, 0, {
                'name': refundable_product.name,
                'product_id': refundable_product.id,
                # 'display_type':'product',
                'product_uom_qty': 1,
                'product_uom': refundable_product.uom_id.id,
                'price_unit': refundable_product.lst_price,
            }
                                    )),
        if other_product:
            sale_order_vals.append((0, 0, {
                'name': other_product.name,
                'product_id': other_product.id,
                # 'display_type':'product',
                'product_uom_qty': 1,
                'product_uom': other_product.uom_id.id,
                'price_unit': other_product.lst_price,
            }
                                    )),
        if maid_product:
            sale_order_vals.append((0, 0, {
                'name': maid_product.name,
                'product_id': maid_product.id,
                # 'display_type':'product',
                'product_uom_qty': 1,
                'product_uom': maid_product.uom_id.id,
                'price_unit': maid_product.lst_price,
            }
                                    )),
        if entry_product:
            sale_order_vals.append((0, 0, {
                'name': entry_product.name,
                'product_id': entry_product.id,
                # 'display_type':'product',
                'product_uom_qty': 1,
                'product_uom': entry_product.uom_id.id,
                'price_unit': entry_product.lst_price,

            },),
                                   )
        if extra_charge_product:
            for extra_charge in extra_charge_product:
                sale_order_vals.append((0, 0, {
                    'name': extra_charge.name,
                    'product_id': extra_charge.id,
                    # 'display_type':'product',
                    'product_uom_qty': 1,
                    'product_uom': extra_charge.uom_id.id,
                    'price_unit': extra_charge.lst_price,

                },),
                                       )

        dependent_male_child_id = self.env['ir.config_parameter'].sudo().get_param('child_male_id', default=False)
        dependent_male_child = self.env['product.product'].browse(int(dependent_male_child_id))

        dependent_female_child_id = self.env['ir.config_parameter'].sudo().get_param('child_female_id', default=False)
        dependent_female_child = self.env['product.product'].browse(int(dependent_female_child_id))

        dependent_parent_prod = self.env['ir.config_parameter'].sudo().get_param('dependent_parent_id', default=False)
        dependent_parent_product = self.env['product.product'].browse(int(dependent_parent_prod))

        normal_charge_id_prod = self.env['ir.config_parameter'].sudo().get_param('normal_charge_id', default=False)
        normal_charge_id_product = self.env['product.product'].browse(int(normal_charge_id_prod))

        if normal_charge_id_product:
            sale_order_vals.append((0, 0, {
                'name': normal_charge_id_product.name,
                'product_id': normal_charge_id_product.id,
                # 'display_type':'product',
                'product_uom_qty': 1,
                'product_uom': normal_charge_id_product.uom_id.id,
                'price_unit': normal_charge_id_product.lst_price
            }))

        if self.line_ids:
            for dep in self.line_ids:
                if dependent_male_child or dependent_female_child or dependent_parent_product:
                    if dep.dependent_type == 'son' and int(dep.age_year) > 21:
                        sale_order_vals.append((0, 0, {
                            'name': dependent_male_child.name,
                            'product_id': dependent_male_child.id,
                            # 'display_type':'product',
                            'product_uom_qty': 1,
                            'product_uom': dependent_male_child.uom_id.id,
                            'price_unit': dependent_male_child.lst_price,
                        }))
                    elif dep.dependent_type == 'daughter' and dep.marital_status == 'single' and int(dep.age_year) > 21:
                        sale_order_vals.append((0, 0, {
                            'name': dependent_female_child.name,
                            'product_id': dependent_female_child.id,
                            # 'display_type':'product',
                            'product_uom_qty': 1,
                            'product_uom': dependent_female_child.uom_id.id,
                            'price_unit': dependent_female_child.lst_price,
                        }))
                    elif self.dependent_type == 'father' or self.dependent_type == 'mother' and int(dep.age_year) > 60:
                        sale_order_vals.append((0, 0, {
                            'name': dependent_parent_product.name,
                            'product_id': dependent_parent_product.id,
                            # 'display_type':'product',
                            'product_uom_qty': 1,
                            'product_uom': dependent_parent_product.uom_id.id,
                            'price_unit': dependent_parent_product.lst_price,
                        }))

        sale_order = self.env['sale.order'].create({
            'partner_id': record.id,
            'order_line': sale_order_vals,
        })

        # rec = self.env['sale.order'].create({
        #     'partner_id': record.id,
        #     'recurrence_id': self.env.ref('sale_temporal.recurrence_monthly').id,
        #     'validity_date': self.card_expiry,
        #     'end_date': self.card_expirey,
        #     'membership_no': self.membership_no,
        #     'order_line': sale_order_vals,
        #     # 'invoice_id': self.move_id.id
        #
        # })
        template_download_id = self.env.ref("kg_membership.mail_template_payment_link")

        '''
        **********************************************
        *************Commented temporarly*************
        for line in self:
            msg = '<p>Dear ' + str(line.member_name) + ',</p><br/>'
            msg += 'Your registration process is approved' + '<br/><br/>'
            msg += 'Your payment link is <a href="' + str(sale_order._compute_link(sale_order)) + '">Click Here</a><br/><br/>'
            msg += '<br/><p style=font-size:10px;color:#dee2e6>This is an automated email from odoo ERP</p>'
            email_values = {'email_to': str(line.email), 'body_html': msg, }
            mail = line.env['mail.template'].browse(template_download_id.id).send_mail(line.id,
                                                                                       email_values=email_values,
                                                                                       force_send=True)
            '''

        self.write({'state': 'ceo', 'member_id': record.id, 'sale_id': sale_order.id})

    def action_submit(self):
        """Open the corporate wizard instead of directly submitting."""
        for obj in self:

            if obj.membership_type.is_corporate:
                if not obj.corporate_id:
                    raise UserError('Choose a Corporate ')
                return {
                    'name': 'Corporate Membership',
                    'type': 'ir.actions.act_window',
                    'view_mode': 'form',
                    'res_model': 'corporate.membership.wizard',
                    'target': 'new',
                    'context': {'default_registration_id': self.id},
                }
            else:

                obj._submit_after_wizard()

    def action_approve_ceo(self):
        receiver = self.env.ref('kg_membership.group_vice_chairman')
        partners = []
        subtype_ids = self.env['mail.message.subtype'].search([('res_model', '=', 'member.registration')]).ids
        if receiver.users:
            for user in receiver.users:
                self.message_subscribe(partner_ids=[user.partner_id.id], subtype_ids=subtype_ids)
                partners.append(user.partner_id.id)
                body = _(u'Dear ' + user.name + '. Please check and approve the Membership.')
            self.message_post(body=body, partner_ids=partners)

        '''
        **********************************************
        *************Commented temporarly*************

        template_download_id = self.env.ref("kg_membership.mail_template_chairman_approval")
        for line in self:
            msg = '<p>Dear ' + str(line.member_name) + ',</p><br/>'
            msg += 'Your registration process is approved by CEO' + '<br/><br/>'
            msg += '<br/><p style=font-size:10px;color:#dee2e6>This is an automated email from odoo ERP</p>'
            email_values = {'email_to': str(line.email), 'body_html': msg, }
            mail = line.env['mail.template'].browse(template_download_id.id).send_mail(line.id,
                                                                                       email_values=email_values,
                                                                                       force_send=True)
                                                                                       '''
        self.write({'state': 'vice'})

    def action_approve_vice_chairman(self):
        receiver = self.env.ref('kg_membership.group_chairman')
        partners = []
        subtype_ids = self.env['mail.message.subtype'].search([('res_model', '=', 'member.registration')]).ids
        if receiver.users:
            for user in receiver.users:
                self.message_subscribe(partner_ids=[user.partner_id.id], subtype_ids=subtype_ids)
                partners.append(user.partner_id.id)
                body = _(u'Dear ' + user.name + '. Please check and approve the membership.')
            self.message_post(body=body, partner_ids=partners)
        '''
                **********************************************
                *************Commented temporarly*************
        template_download_id = self.env.ref("kg_membership.mail_template_chairman_approval")
        for line in self:
            msg = '<p>Dear ' + str(line.member_name) + ',</p><br/>'
            msg += 'Your registration process is approved by Vice Chairman' + '<br/><br/>'
            msg += '<br/><p style=font-size:10px;color:#dee2e6>This is an automated email from odoo ERP</p>'
            email_values = {'email_to': str(line.email), 'body_html': msg, }
            mail = line.env['mail.template'].browse(template_download_id.id).send_mail(line.id,
                                                                                       email_values=email_values,
                                                                                       force_send=True)'''
        self.write({'state': 'chairman'})

    def action_approve_chairman(self):
        self.write({'chairman_approved': True})
        template_download_id = self.env.ref("kg_membership.mail_template_chairman_approval")
        for line in self:
            msg = '<p>Dear ' + str(line.member_name) + ',</p><br/>'
            msg += 'Your registration process is approved by Chairman' + '<br/><br/>'
            msg += '<br/><p style=font-size:10px;color:#dee2e6>This is an automated email from odoo ERP</p>'
            email_values = {'email_to': str(line.email), 'body_html': msg, }
            mail = line.env['mail.template'].browse(template_download_id.id).send_mail(line.id,
                                                                                       email_values=email_values,
                                                                                       force_send=True)

        # invoice.action_post()

        # amount = self.amount
        # invoice = self.env['account.move'].create({
        #     'partner_id': partner.id,
        #     'move_type': 'out_invoice',
        #     'line_ids': [
        #         (0, 0, {
        #             'name': self.name,
        #             'account_id': record.property_account_receivable_id.id, # replace with the ID of the account to credit
        #             'debit': amount,
        #             'credit': 0.0,
        #         }),
        #         (0, 0, {
        #             'name': self.name,
        #             'account_id': record.property_account_payable_id.id, # replace with the ID of the account to debit
        #             'debit': 0.0,
        #             'credit': amount,
        #         })
        #     ]
        # })
        # invoice.action_post()

        # for data in self:
        #     invoice = self.env['account.move']
        #     # journal = self.journal_id
        #     journal = self.env['account.journal'].search([('name','=','Customer Invoices')],limit=1)
        #     lines = []
        #     dat = self.env['res.partner'].search([])
        #     for rec in data:
        #         vals = {'account_id': record.property_account_receivable_id.id,
        #                 'partner_id': record.id or False,
        #                 'credit': rec.amount,
        #                 'debit': 0.00}
        #         lines.append((0, 0, vals))
        #     lines.append((0, 0, {'account_id': data.account_id.id,
        #                          'partner_id': False,
        #                          'credit': 0.00,
        #                          'debit': data.amount}))
        #     vals = {'ref': record.name,
        #             'partner_id': record.id,
        #             'move_type': 'out_invoice',
        #             'journal_id': journal.id,
        #             'date': self.date,
        #             'line_ids': lines}
        #     inv = invoice.create(vals)
        #     inv.action_post()

    def action_confirm(self):
        for obj in self:
            if obj.membership_type.is_corporate:
                if obj.sale_id.state not in ('sale', 'done'):
                    raise UserError(_('You cannot confirm registration without confirming sale order'))

                if obj.corporate_id:
                    corporate = self.env['res.partner'].search([('corporate_id', '=', obj.corporate_id.id),('status','=','active')])
                    count = len(corporate)
                    no_allowed = obj.corporate_id.max_no_allowed
                    if count > no_allowed:
                        raise ValidationError(_("Limit for creating corporate member exceeds"))
                    corporate = obj.corporate_id
                    if obj.corporate_action_type == 'add':
                        corporate.write({'child_ids': [(4, obj.member_id.id)]})

                    elif obj.corporate_action_type == 'replace':
                        if not obj.replace_member_id:
                            raise ValidationError(_("Please select a member to replace."))

                        if not obj.replace_member_id.id in corporate.child_ids.ids:
                            raise ValidationError(_("The member to replace does not belong to this corporate."))

                        corporate.write({'child_ids': [(4, obj.member_id.id)]})

                        corporate.write({'transfer_child_ids': [(4, obj.replace_member_id.id)]})

                        corporate.write({'child_ids': [(3, obj.replace_member_id.id)]})

                if obj.corporate_action_type == 'replace' and obj.replace_member_id:
                    old_number = obj.replace_member_id.membership_no
                    if not old_number:
                        raise UserError(_("Selected member does not have a membership number."))

                    # 🔹 Use only the root base number before first T
                    base_number = old_number.split("T")[0]
                    print(f"🔹 Base membership number: {base_number}")

                    # Transfer old member
                    obj.replace_member_id.write({'status': 'transfer'})
                    print(f"✅ Old member {obj.replace_member_id.id} set to transfer")

                    # --- find max transfer suffix ---
                    import re
                    existing_numbers = self.env['res.partner'].search([
                        ('membership_no', 'like', base_number + 'T%')
                    ]).mapped('membership_no')
                    print(f"🔍 Existing replacement numbers: {existing_numbers}")

                    # Extract numeric suffixes only
                    suffixes = []
                    for num in existing_numbers:
                        match = re.match(rf"{base_number}T(\d+)$", num)
                        if match:
                            suffixes.append(int(match.group(1)))
                            print(f"📌 Found existing suffix {match.group(1)} in {num}")

                    max_suffix = max(suffixes) if suffixes else 0
                    print(f"📌 Max suffix found: {max_suffix}")

                    # 🔹 Generate new membership number
                    new_number = f"{base_number}T{max_suffix + 1}"
                    print(f"✨ New membership number generated: {new_number}")

                    # Update new member
                    obj.member_id.write({
                        'free_member': True,
                        'email': obj.email,
                        'membership_no': new_number,
                        'status': 'active',
                    })
                    print(f"✅ New member {obj.member_id.id} updated with number {new_number}")

                    # Add history
                    history_vals = {
                        'new_member_id': obj.member_id.id,
                        'corporate_id': obj.corporate_id.id,
                        'old_member_id': obj.replace_member_id.id,
                        'new_member_no': obj.member_id.membership_no,
                        'old_member_no': obj.replace_member_id.membership_no,
                        'transferred_date': fields.Datetime.now(),
                    }
                    print(f"📝 History record prepared: {history_vals}")

                    obj.corporate_id.write({
                        'history_ids': [(0, 0, history_vals)]
                    })
                    print(f"✅ History added for corporate_id {obj.corporate_id.id}")

                    # Assign dependent numbers with 'T' suffix as well
                    count, c, m, a = 1, 1, 1, 1
                    for d in obj.line_ids:
                        age_yrs = 0
                        if d.dob:
                            dob = str(d.dob)
                            today = str(datetime.today().date())
                            d1 = datetime.strptime(dob, '%Y-%m-%d')
                            d2 = datetime.strptime(today, '%Y-%m-%d')
                            delta = relativedelta(d2, d1)
                            age_yrs = delta.years

                        if d.dependent_type in ['wife', 'husband']:
                            membership_no = new_number + 'S'
                        elif d.dependent_type == 'maid':
                            membership_no = new_number + 'M' + str(m)
                            m += 1
                        elif d.dependent_type in ['son', 'daughter'] and age_yrs < 21:
                            membership_no = new_number + 'C' + str(c)
                            c += 1
                        elif d.dependent_type in ['son', 'daughter'] and age_yrs >= 21:
                            membership_no = new_number + 'A' + str(a)
                            a += 1
                        else:
                            membership_no = new_number + 'P' + str(count)
                            count += 1

                        d.dependent_id.write({
                            'membership_no': membership_no,
                            'free_member': True,
                            'status': 'active'
                        })
                        print(f"👨‍👩‍👧 Dependent {d.dependent_id.id} updated with number {membership_no}")

                    obj.write({'state': 'done'})
                    print(f"🎯 Corporate action {obj.id} marked as done")
                    continue
            # If Add New → fall through to normal sequence logic
                # no special handling here, let the normal flow run below

            # ---------------- Normal Flow ----------------
            if obj.sale_id.state not in ('sale', 'done'):
                raise UserError(_('You cannot confirm registration without confirming sale order'))

            if obj.sale_id.invoice_status == 'to invoice':
                invoice_lines = []
                for line in obj.sale_id.order_line:
                    vals = {
                        'name': line.name,
                        'price_unit': line.price_unit,
                        'quantity': line.product_uom_qty,
                        'product_id': line.product_id.id,
                        'member_id': line.member_id.id,
                        'product_uom_id': line.product_uom.id,
                        'tax_ids': [(6, 0, line.tax_id.ids)],
                        'sale_line_ids': [(6, 0, [line.id])],
                    }
                    invoice_lines.append((0, 0, vals))

                if invoice_lines:
                    invoice_id = self.env['account.move'].create({
                        'move_type': 'out_invoice',
                        'invoice_origin': self.sale_id.name,
                        'invoice_user_id': self.sale_id.user_id.id,
                        'partner_id': self.sale_id.partner_invoice_id.id,
                        'currency_id': self.sale_id.pricelist_id.currency_id.id,
                        'invoice_line_ids': invoice_lines
                    })
                    invoice_id.action_post()
                    (self.sale_id.payment_id.line_ids + self.sale_id.invoice_ids.line_ids).filtered(
                        lambda
                            line: line.account_id == self.sale_id.payment_id.destination_account_id and not line.reconciled
                    ).reconcile()

            if self.membership_type.cat_seq:
                sequence_cat = self.membership_type.cat_seq.code
                sequence = self.env['ir.sequence'].next_by_code(sequence_cat)
            else:
                sequence = self.env['ir.sequence'].next_by_code('member.sequence')

            obj.member_id.write({
                'free_member': True,
                'email': obj.email,
                'membership_no': sequence,
                'status': 'active'
            })

            # Dependents for normal case
            count, c, m, a = 1, 1, 1, 1
            for d in obj.line_ids:
                age_yrs = 0
                if d.dob:
                    dob = str(d.dob)
                    today = str(datetime.today().date())
                    d1 = datetime.strptime(dob, '%Y-%m-%d')
                    d2 = datetime.strptime(today, '%Y-%m-%d')
                    delta = relativedelta(d2, d1)
                    age_yrs = delta.years

                if d.dependent_type in ['wife', 'husband']:
                    membership_no = obj.member_id.membership_no + 'S'
                elif d.dependent_type in ['maid']:
                    membership_no = obj.member_id.membership_no + 'M' + str(m)
                    m += 1
                elif d.dependent_type in ['son', 'daughter'] and age_yrs < 21:
                    membership_no = obj.member_id.membership_no + 'C' + str(c)
                    c += 1
                elif d.dependent_type in ['son', 'daughter'] and age_yrs >= 21:
                    membership_no = obj.member_id.membership_no + 'A' + str(a)
                    a += 1
                else:
                    membership_no = obj.member_id.membership_no + 'P' + str(count)
                    count += 1

                d.dependent_id.write({
                    'membership_no': membership_no,
                    'free_member': True,
                    'status': 'active'
                })

            # Finalize registration
            obj.write({'state': 'done'})

            # Create documents
            for docs in obj.doc_line_ids:
                obj.env['partner.documents'].create({
                    'partner_id': obj.member_id.id,
                    'name': docs.documents_name,
                    'doc_attachment_ids': docs.documents_ids,
                    'document_type': docs.document_type.id
                })
            if obj.line_ids.doc_line_ids:
                for doc in obj.line_ids.doc_line_ids:
                    for record in obj.line_ids:
                        obj.env['partner.documents'].create({
                            'partner_id': record.dependent_id.id,
                            'name': doc.documents_name,
                            'doc_attachment_ids': doc.documents_ids,
                            'document_type': doc.document_type.id
                        })

            # Corporate max limit check
            if obj.corporate_id:
                print('corportaeee')
                corporate = self.env['res.partner'].search([('corporate_id', '=', obj.corporate_id.id),('status','=','active')])
                count = len(corporate)
                no_allowed = obj.corporate_id.max_no_allowed
                if count > no_allowed:
                    raise ValidationError(_("Limit for creating corporate member exceeds"))
                if obj.corporate_action_type == 'add':
                    corporate.write({'child_ids': [(4, obj.member_id.id)]})

                elif obj.corporate_action_type == 'replace':
                    if not obj.replace_member_id:
                        raise ValidationError(_("Please select a member to replace."))

                    if not obj.replace_member_id.id in corporate.child_ids.ids:
                        raise ValidationError(_("The member to replace does not belong to this corporate."))

                    corporate.write({'child_ids': [(4, obj.member_id.id)]})

                    corporate.write({'transfer_child_ids': [(4, obj.replace_member_id.id)]})

                    corporate.write({'child_ids': [(3, obj.replace_member_id.id)]})

            obj.env['kg.notification'].create({
                'name': f"Membership Created",
                'type': 'user_noti',
                'description': f" {obj.member_id.name} Your Membership is Created with membership no as {obj.member_id.membership_no}.",
                'state': 'un_read',
                'member_id': obj.member_id.id if obj.member_id else False,
            })

            obj.member_id.action_password_send_registration()

    def action_reject_chairman(self):
        self.message_post(body="Chairman Rejected")
        self.sale_id.action_cancel()
        self.write({'state': 'draft'})

    def action_reject_vicechairman(self):
        self.message_post(body="Vice Chairman Rejected")
        self.sale_id.action_cancel()
        self.write({'state': 'draft'})

    def action_reject_ceo(self):
        self.message_post(body="CEO Rejected")
        self.sale_id.action_cancel()
        self.write({'state': 'draft'})

    def get_member(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Member',
            'view_mode': 'form',
            'res_model': 'res.partner',
            'res_id': self.member_id.id,
            'view_id': self.env.ref('kg_membership.kg_res_partner_view_form').id,
            # 'views': [(False, 'form')],
            # 'views':[[ 'form']],
            # 'domain': [('id', '=', self.member_id.id)],
            'context': "{'create': False}"
        }

    def get_subscription(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Subscription',
            'view_mode': 'form',
            'res_model': 'sale.order',
            'res_id': self.subscript_id.id,
            'views': [(False, 'form')],
            # 'domain': [('id', '=', self.subscript_id)],
            'context': "{'create': False}"
        }

    def get_sale_order(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Sale Order',
            'view_mode': 'form',
            'res_model': 'sale.order',
            'res_id': self.sale_id.id,
            'views': [(False, 'form')],
            # 'domain': [('id', '=', self.subscript_id)],
            'context': "{'create': False}"
        }

    def get_invoice(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Invoice',
            'view_mode': 'form',
            'res_model': 'account.move',
            'res_id': self.move_id.id,
            'views': [(False, 'form')],
            # 'domain': [('id', '=', self.subscript_id)],
            'context': "{'create': False}"
        }

    @api.model
    def create(self, vals):
        if vals['emirates_id']:
            em_id = self.env['member.registration'].search(
                [('emirates_id', '=', vals['emirates_id'])])
            print(em_id,'em_idem_idem_idem_id')
            if len(em_id) > 1:
                raise ValidationError(_('Emirates ID already exists!'))
        vals['name'] = self.env['ir.sequence'].next_by_code('membership.registration') or _('New')

        request = super(MemberRegistration, self).create(vals)

        return request


class MembershipRegistrationLine(models.Model):
    _name = 'member.registration.line'

    registration_id = fields.Many2one('member.registration')
    dependent_id = fields.Many2one('res.partner')
    member_id = fields.Many2one('res.partner')
    firstname = fields.Char(string='First Name')
    sur_name = fields.Char(string='Surname')
    membership_no = fields.Char('Membership No')
    is_dependent = fields.Boolean(string='is_dependent')
    dependent_type = fields.Selection([
        ('father', 'Father'),
        ('mother', 'Mother'),
        ('wife', 'Wife'),
        ('husband', 'Husband'),
        ('son', 'Son'),
        ('daughter', 'Daughter'),
        ('maid', 'Maid'),
    ], string="Dependent Type", required=True)
    fee = fields.Float(string='Fee')
    age = fields.Char(string='Age', compute='compute_age', store=True)
    age_year = fields.Char(compute='compute_age', store=True)
    gender = fields.Selection([
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Others'), ], string="Gender")
    passport_no = fields.Char(string='Passport No')
    dob = fields.Date(string='Dob', required=True, date_format='%d/%m/%Y')
    image = fields.Binary(string='Photo')
    marital_status = fields.Selection(string="Marital Status", selection=[('married', 'Married'), ('single', 'Single')],
                                      required=True)
    card_expiry = fields.Date(string='Card Validity', default=lambda self: self._default_date(), date_format='%d/%m/%Y')
    passport_validity = fields.Date(string='Passport Validity', date_format='%d/%m/%Y')
    visa_validity = fields.Date(string='Visa Validity', date_format='%d/%m/%Y')
    occupation_id = fields.Many2one('member.occupation', string='Occupation')
    employer_id = fields.Many2one('member.employer', string='Employer')
    employed_with = fields.Char(string='Employer')
    profession_id = fields.Many2one('member.profession', string='Profession')
    designation_id = fields.Many2one('job.designation', string='Designation')
    designation = fields.Char(string='Designation')
    industry = fields.Char(string='Industry')
    kg_industry_id = fields.Many2one('member.industry', string='Industry')
    emirates_id = fields.Char(string='Emirates ID')
    nationality = fields.Many2one('res.country', string='Nationality')
    doc_line_ids = fields.One2many('dependent.doc.line', 'registration_doc_id')
    membership_type_id = fields.Many2one('member.category', string='Membership Type')
    whatsapp_no = fields.Char(string='Whatsapp No')
    country_code = fields.Selection([
        ('+91', '+91 (India)'),
        ('+971', '+971 (United Arab Emirates)'),
        ('+974', '+974 (Qatar)'),
        ('+965', '+965 (Kuwait)'),
        ('+966', '+966 (Saudi Arabia)'),
        ('+1', '+1 (United States)'),
        ('+44', '+44 (United Kingdom)'),
        ('+61', '+61 (Australia)'),
        ('+86', '+86 (China)'),
        ('+81', '+81 (Japan)'),
        ('+33', '+33 (France)'),
        ('+49', '+49 (Germany)'),
        # Add more options for other country codes
    ], string='Country Code')
    telephone = fields.Char(string='Whatsapp No', compute='_compute_combined_tel_no', store=True)
    tel_no = fields.Char('Tel.No', required=True, default="+971")
    email = fields.Char(string='Email')
    user_check = fields.Boolean(string="check field", compute='get_user')

    @api.depends('user_check')
    def get_user(self):
        res_user = self.env['res.users'].search([('id', '=', self._uid)])
        if res_user.has_group('kg_membership.group_receptionist'):
            self.user_check = True
        else:
            self.user_check = False

    @api.depends('country_code', 'whatsapp_no')
    def _compute_combined_tel_no(self):
        for record in self:
            if record.country_code and record.whatsapp_no:
                record.telephone = record.country_code + record.whatsapp_no

    # @api.onchange('dob')
    # def card(self):
    #     for line in self:

    def _default_date(self):
        today = datetime.today()
        if today.month <= 3:
            return datetime(today.year, 3, 31).date()
        else:
            return datetime(today.year + 1, 3, 31).date()

    @api.onchange('dob', 'dependent_type', 'marital_status')
    def compute_fee(self):
        for line in self:
            if line.dob:

                if line.dob < date.today():
                    dob = str(line.dob)
                    today = str(datetime.today().date())
                    d1 = datetime.strptime(dob, '%Y-%m-%d')
                    d2 = datetime.strptime(today, '%Y-%m-%d')
                    delta = relativedelta(d2, d1)
                    age_yrs = delta.years

                    if age_yrs > 26 and self.dependent_type == 'son':
                        raise UserError(_('You cannot add a dependent(Male) whose age is above 26'))
                    if age_yrs > 21 and self.marital_status == 'married' and self.dependent_type == 'daughter':
                        raise UserError(_('You cannot add a dependent(Female) whose age is above 21 and married'))
                    # if age_yrs < 60 and self.dependent_type == 'father':
                    #     raise UserError(_('You cannot add a dependent(Parent) whose age is below 60'))
                    # if age_yrs < 60 and self.dependent_type == 'mother':
                    #     raise UserError(_('You cannot add a dependent(Parent) whose age is below 60'))
                    if age_yrs > 21 and age_yrs < 26 and self.dependent_type == 'son':
                        prod = self.env['product.template'].search([('name', '=', 'dependent charge')])
                        line.fee = prod.list_price
                    elif age_yrs > 21 and self.marital_status == 'single' and self.dependent_type == 'daughter':
                        prod = self.env['product.template'].search([('name', '=', 'dependent charge')])
                        line.fee = prod.list_price
                    elif age_yrs > 60 and self.dependent_type == 'father' or self.dependent_type == 'mother':
                        prod = self.env['product.template'].search([('name', '=', 'dependent charge')])
                        line.fee = prod.list_price
                else:
                    raise ValidationError(_('Date of Birth  should not be greater than today date'))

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
                    line.age_year = delta.years
                    line.age = str(delta.years) + 'Year ' + str(delta.months) + 'month(s) ' + str(delta.days) + 'days'

    @api.constrains('dob')
    def check_dob(self):
        for rec in self:
            if rec.dob:
                if rec.dob > date.today():
                    raise ValidationError(_('Date of Birth  should not be greater than today date'))

    @api.onchange('passport_validity', 'visa_validity')
    def check_dates(self):
        for line in self:
            if line.passport_validity:
                if line.passport_validity < date.today():
                    raise ValidationError(_('Passport Validity  should be greater than todays date'))


class MembershipCategory(models.Model):
    _name = 'member.category'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'
    _order = "sequence"

    sequence = fields.Integer(string='Sequence')
    name = fields.Char(string='Name')
    product_id = fields.Many2one('product.template')
    prod_id = fields.Many2one('product.product', string='Membership')
    entrance_fee_prod = fields.Many2one('product.product', string='Entrance Fee(Non-Refundable)')
    refundable_deposit_prod = fields.Many2one('product.product', string='Refundable Deposit')
    annual_subs_prod = fields.Many2one('product.product', string='Indiaclub Annual Subscription')
    maid_prod = fields.Many2one('product.product', string='Maid')
    other_prod = fields.Many2one('product.product', string='Others')
    cat_seq = fields.Many2one('ir.sequence', string="Sequence")
    is_hon_guest = fields.Boolean(string='Hon. Guest Member')
    is_adult = fields.Boolean(string='Is Adult')
    is_parent = fields.Boolean(string='Is Parent')
    is_maid = fields.Boolean(string='Is Maid')
    is_family = fields.Boolean('Family')
    is_single = fields.Boolean('Single')
    is_corporate = fields.Boolean('Corporate')


    def view_members(self):
        members = self.env['res.partner'].sudo().search([('membership_type_id', '=', self.id)])
        return {
            'name': _(str(self.name) + '- Members'),
            'res_model': 'res.partner',
            'view_mode': 'kanban,tree,form',
            "views": [[self.env.ref('kg_membership.kg_res_partner_view_kanban').id, "kanban"],
                      [self.env.ref('kg_membership.kg_res_partner_view_tree').id, "tree"],
                      [self.env.ref('kg_membership.kg_res_partner_view_form').id, "form"]],
            "context": {"create": False},
            'type': 'ir.actions.act_window',
            'domain': [('id', 'in', members.ids)],
        }


class AccountMove(models.Model):
    _inherit = 'account.move'


    cancel_id = fields.Many2one('membership.cancellation')
    renewal_id = fields.Many2one('membership.renewal')
    conversion_id = fields.Many2one('membership.conversion')

    @api.model
    def create(self, vals):
        partner_id = vals.get('partner_id')
        if partner_id:
            partner = self.env['res.partner'].browse(partner_id)
            # Block if customer is 'cancel' and user is NOT in system admin group
            if partner.status == 'cancel' and not self.env.user.has_group('base.group_system'):
                raise ValidationError("You cannot create a Sale Order for a Cancelled Member")
        return super(AccountMove, self).create(vals)




class ClubGuest(models.Model):
    _name = 'club.guest'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name')
    id_type = fields.Char(string='ID Type')
    id_no = fields.Char(string='ID Number')
    guest_type = fields.Char(string='Guest Type')
    company_id = fields.Many2one('res.company', 'Company',
                                 default=lambda self: self.env.user.company_id.id, index=1)


class DocumentTypes(models.Model):
    _name = 'kg.document.types'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name')
    days = fields.Char(string='Days')
    is_expiry = fields.Boolean(string='Expiry Date Mandatory')
    show_in_portal = fields.Boolean(string='Show in Portal',tracking=True)
    is_mandatory = fields.Boolean(string='Mandatory')



class PartnerDocuments(models.Model):
    _name = 'partner.documents'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Document Number')
    partner_id = fields.Many2one('res.partner', string='Partner')
    document_type = fields.Many2one('kg.document.types')
    docs_file = fields.Binary(string='Document')
    doc_attachment_ids = fields.Many2many('ir.attachment', string='Attachment')
    issue_date = fields.Date(string='Issue Date', date_format='%d/%m/%Y')
    expiry_date = fields.Date(string='Expiry Date', date_format='%d/%m/%Y')
    descript = fields.Text(string='Description')


class CancelReasons(models.Model):
    _name = 'closing.reasons'

    name = fields.Char(string='Reason')


class MembershipRegistrationDocumentsLine(models.Model):
    _name = 'member.registration.doc.line'

    registration_doc_id = fields.Many2one('member.registration')
    documents_file = fields.Binary(string='Document', attachment=True)
    documents_ids = fields.Many2many('ir.attachment', string='Documents', attachment=True)
    # documents_id = fields.Many2one('ir.attachment',string='Documents',attachment=True)
    documents_name = fields.Char('Documents Name')
    expiry_date = fields.Date(string='Expiry Date', date_format='%d/%m/%Y')
    document_type = fields.Many2one('kg.document.types', string='Document Type')
    show_in_portal = fields.Boolean(string='Show in Portal', compute='_compute_show_in_portal')
    is_mandatory = fields.Boolean(string='Mandatory')

    def _compute_show_in_portal(self):
        for record in self:
            if record.document_type:
                record.show_in_portal = record.document_type.show_in_portal


class DependentDocumentsLine(models.Model):
    _name = 'dependent.doc.line'

    registration_doc_id = fields.Many2one('member.registration.line')
    dep_doc_id = fields.Many2one('dependent.registration')
    documents_file = fields.Binary(string='Document', attachment=True)
    documents_ids = fields.Many2many('ir.attachment', string='Documents', attachment=True)
    # documents_id = fields.Many2one('ir.attachment',string='Documents',attachment=True)
    documents_name = fields.Char('Documents Name')
    expiry_date = fields.Date(string='Expiry Date', date_format='%d/%m/%Y')
    document_type = fields.Many2one('kg.document.types', string='Document Type')


class KgSaleOrder(models.Model):
    _inherit = 'sale.order'

    payment_link = fields.Char(compute='_compute_links')
    access_token_sale = fields.Char(compute='portal_ensure_token',store=True,copy=False)

    def _compute_links(self):

        for payment_link in self:
            related_document = payment_link
            base_url = related_document.get_base_url()  # Don't generate links for the wrong website
            url_params = {
                'reference': urls.url_quote(payment_link.name),
                'amount': payment_link.amount_total,
                'access_token': payment_link._get_access_token(),
            }

            payment_link.payment_link = f'{base_url}/payment/pay?{urls.url_encode(url_params)}'

    def _get_access_token(self):
        # self.ensure_one()
        return payment_utils.generate_access_token(
            self.partner_id.id, self.amount_total, self.currency_id.id
        )

    @api.depends('access_token', 'partner_id')
    @api.constrains('partner_id')
    def portal_ensure_token(self):
        """ Get the current record access token """
        for rec in self:
            if not rec.access_token:
                rec.sudo().write({'access_token_sale': str(uuid.uuid4())})

    def _compute_link(self, inv_id):
        for payment_link in self:
            # related_document = self.env[self.env.context.get('active_model')].browse(payment_link.id)
            related_document = inv_id
            base_url = related_document.get_base_url()  # Don't generate links for the wrong website
            url_params = {
                'reference': urls.url_quote(payment_link.name),
                'amount': self.amount_total,
                'access_token': self.access_token_sale,
                # **self._get_additional_link_values(),
            }
            return f'{base_url}/payment/pay?{urls.url_encode(url_params)}'

    def _get_additional_link_values(self):
        """ Return the additional values to append to the payment link.

        Note: self.ensure_one()

        :return: The additional payment link values.
        :rtype: dict
        """

        self.ensure_one()
        return {
            'currency_id': self.currency_id.id,
            'partner_id': self.partner_id.id,
            'company_id': self.company_id.id,
        }


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    sale_id = fields.Many2one('sale.order')



    @api.model
    def create(self, vals):
        res = super(AccountPayment, self).create(vals)
        for r in res:
            if r.payment_transaction_id:
                sale = self.env['sale.order'].search([('name', '=', r.payment_transaction_id.reference)])
                sale.payment_id = r.id

            else:
                r.sale_id.payment_id = r.id
        return res


class TransferHistory(models.Model):
    _name = 'transfer.history'
    _description = 'Transfer History'

    parent_id = fields.Many2one('res.partner', 'Parant Id')
    old_category_id = fields.Many2one('member.corporate.transfer', 'Old Category')
    new_category_id = fields.Many2one('member.corporate.transfer', 'New Category')
    name = fields.Char("Transfer Name")

class ResidenceLocation(models.Model):
    _name = 'residence.location'

    name = fields.Char(string="Residence")

class JobDesignation(models.Model):
    _name = 'job.designation'

    name = fields.Char(string="Designation")
