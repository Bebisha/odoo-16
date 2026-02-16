from odoo import _, api, fields, models
from dateutil.relativedelta import relativedelta
from datetime import datetime, timedelta, date
from odoo.exceptions import ValidationError, UserError


class DependentRegistration(models.Model):
    _name = 'dependent.registration'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Reference', copy=False,
                       readonly=True, index=True, default=lambda self: _('New'))
    dependent_name = fields.Char(string='First Name', required=True)
    member_id = fields.Many2one('res.partner', string='Main Member', required=True, )
    dep_surname = fields.Char(string='Surname')
    membership_no = fields.Char('Membership No')
    is_dependent = fields.Boolean(string='is_dependent')
    dependent_id = fields.Many2one('res.partner')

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
    passport_validity = fields.Date(string='Passport Validity', date_format='%d/%m/%Y', required=True)
    visa_validity = fields.Date(string='Visa Validity', date_format='%d/%m/%Y', required=True)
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
    chairman_approved = fields.Boolean(string='Chairman Approved')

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
    date_joining = fields.Date(string='Date of Joining', date_format='%d/%m/%Y', default=date.today())
    state = fields.Selection([
        ('draft', 'Draft'),
        ('ceo', 'CEO'),
        ('vice', 'Vice Chairman'),
        ('chairman', 'Chairman'),
        ('done', 'Done'),
        ('reject', 'Rejected')
    ], string="Status", required=True, tracking=True, default='draft')
    doc_line_ids = fields.One2many('dependent.doc.line', 'dep_doc_id')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)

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
                # today = datetime.today().date()
                # today_yr = today.year
                # delta = line.dob + timedelta(days=(365 * 21))
                # delta_yr = delta.year
                # if delta_yr == today_yr:
                #     if delta < self.card_expiry:
                #         self.card_expiry = delta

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
                    #     raise UserError(_('You cannot add a dependent(Mother) whose age is below 60'))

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

    def action_submit(self):
        self.write({'state': 'ceo'})

    def action_approve_ceo(self):
        self.write({'state': 'vice'})

    def action_approve_vice_chairman(self):
        self.write({'state': 'chairman'})

    def action_approve_chairman(self):
        self.write({'chairman_approved': True})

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

    def action_confirm(self):

        suffix = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S',
                  'T', 'U', 'V', 'W', 'X', 'Y', 'Z']

        # for d in self:
        count = 1
        dependents = self.env['res.partner'].create({
            'parent_id': self.member_id.id,
            'name': self.dependent_name,
            # 'first_name': line.firstname,
            'surname': self.dep_surname,
            'phone': self.tel_no,
            'whatsapp_no': self.telephone,
            'membership_type_id': self.membership_type_id.id,
            'dob': self.dob,
            'email': self.email,
            'age': self.age,
            'image_1920': self.image,
            # 'image': line.image,
            'membership_validity': self.card_expiry,
            'marital_status': self.marital_status,
            'free_member': True,
            'dependent_type': self.dependent_type,
            'employer_id': self.employer_id.id,
            'employed_with': self.employed_with,
            'kg_industry_id': self.kg_industry_id.id,
            'profession_id': self.profession_id.id,
            'designation': self.designation,
            'designation_id': self.designation_id,
            'occupation_id': self.occupation_id.id,
            'passport_no': self.passport_no,
            'passport_validity': self.passport_validity,
            'visa_validity': self.visa_validity,
            'date_join': self.date_joining,
            'residence_id': self.emirates_id,
            'street': self.member_id.street,
            # 'street2': self.street2,
            # 'city': self.city,
            # 'state_id': self.state_id.id,
            # 'zip': self.zip,
            # 'country_id': self.country_id.id,
            # 'gender': line.gender,
            'nationality': self.nationality,
            'status': 'active',
            'company_id': self.env.company.id,

            # 'fee': line.fee
            # 'membership_no': self.member_id.membership_no + '-' + suffix[count],

        })

        if self.dob:
            dob = str(self.dob)
            today = str(datetime.today().date())
            d1 = datetime.strptime(dob, '%Y-%m-%d')
            d2 = datetime.strptime(today, '%Y-%m-%d')
            delta = relativedelta(d2, d1)
            age_yrs = delta.years
        new_today = datetime.now().date()

        self.dependent_id = dependents.id
        no_child = len(self.member_id.child_ids.filtered(
            lambda x: x.dependent_type in ['son', 'daughter'] and (new_today - x.dob).days < 21 * 365))
        no_child_adult = len(self.member_id.child_ids.filtered(
            lambda x: x.dependent_type in ['son', 'daughter'] and (new_today - x.dob).days >= 21 * 365))
        no_par = len(self.member_id.child_ids.filtered(lambda x: x.dependent_type in ['father', 'mother']))
        no_daugh = len(self.member_id.child_ids.filtered(lambda x: x.dependent_type in ['wife', 'husband']))
        no_maid = len(self.member_id.child_ids.filtered(lambda x: x.dependent_type in ['maid']))

        if self.dependent_id.dependent_type in ['wife', 'husband']:
            # membership_no = self.member_id.membership_no + 'S' + str(no_daugh)
            membership_no = self.member_id.membership_no + 'S'
        elif self.dependent_id.dependent_type in ['son', 'daughter'] and age_yrs < 21:
            membership_no = self.member_id.membership_no + 'C' + str(no_child)

        elif self.dependent_id.dependent_type in ['son', 'daughter'] and age_yrs >= 21:
            membership_no = self.member_id.membership_no + 'A' + str(no_child_adult)
        elif self.dependent_id.dependent_type in ['maid']:
            membership_no = self.member_id.membership_no + 'M' + str(no_maid)
        else:
            membership_no = self.member_id.membership_no + 'P' + str(no_par)
        self.dependent_id.membership_no = membership_no

        for rec in self:
            for docs in rec.doc_line_ids:
                doc = rec.env['partner.documents'].create({
                    'partner_id': rec.dependent_id.id,
                    'name': docs.documents_name,
                    # 'expiry_date': docs.expiry_date,
                    # 'docs_file': docs.documents_file,
                    'doc_attachment_ids': docs.documents_ids,
                    'document_type': docs.document_type.id
                })
        self.write({'state': 'done'})

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('dependent.registration') or _('New')
        request = super(DependentRegistration, self).create(vals)
        return request

    def cron_to_inactive(self):
        members = self.member_id.search([('status', '=', 'active')])
        for rec in members:
            if rec.dob:
                split = rec.age.split()
                strip = split[0].strip()
                if int(strip) >= 21 and rec.dependent_type in ('son', 'daughter'):
                    if rec.dependent_type == 'son':
                        membership_type = self.env['member.category'].search([('name','=','DEPENDANT SON ADULT')])
                    if rec.dependent_type == 'daughter':
                        membership_type = self.env['member.category'].search([('name','=','DEPENDANT DAUGHTER ADULT')])
                    rec.write({
                        'status': 'sexpire',
                        'membership_type_id': membership_type.id if membership_type else False,
                    })


