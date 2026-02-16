from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from datetime import datetime, timedelta
class MemberRequest(models.Model):
    _name = 'member.request'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Many2one('member.registration',string='Member Name')
    partner_id = fields.Many2one('res.partner',string='Member')
    date = fields.Datetime(string="Date")
    absentee_fee = fields.Monetary(string="Charge", compute='get_charge',store=True)
    company_id = fields.Many2one('res.company', 'Company',
                                 default=lambda self: self.env.user.company_id.id, index=1)

    currency_id = fields.Many2one('res.currency', string='Currency',
                                  default=lambda self: self.env.user.company_id.currency_id.id,
                                  required=True)
    member_type = fields.Many2one('member.category',string='Membership Category')
    start_date = fields.Date(string='Start Date')
    end_date = fields.Date(string='End Date')
    payment_period =fields.Char(string='Payment Period')
    payment_period_id =fields.Many2one('sale.temporal.recurrence',required=True)
    duration = fields.Char(string='Duration', compute='get_duration',store=True)
    state = fields.Selection([
                                 ('draft', 'Draft'),
                                 ('approve', 'Approved'),
                                 ('reject', 'Rejected'),
                                ],required=True, tracking=True, default='draft')

    attach = fields.Binary(string='Attach File')

    hide = fields.Boolean(string='Hide', compute="_compute_hide")

    @api.onchange('partner_id')
    def onchange_member(self):
        self.member_type = self.partner_id.membership_type_id.id

    @api.depends('member_type')
    def _compute_hide(self):
        # simple logic, but you can do much more here
        if self.member_type.name == 'Country':
            self.hide = False
        else:
            self.hide = True

    # @api.onchange('member_type')
    # def onchange_member_type(self):
    #

    def action_approve(self):
        return self.write({'state': 'approve'})

    def action_reject(self):
        self.write({'state': 'reject'})

    # @api.depends('start_date','end_date')
    # def get_duration(self):
    #     if self.start_date and self.end_date:
    #         start_date = str(self.start_date)
    #         end_date = str(self.end_date)
            # d1 = datetime.strptime(start_date,'%Y-%m-%d ')
            # d2 = datetime.strptime(end_date, '%Y-%m-%d')
            # d3 = abs((d1 - d2).days)
            # self.duration=d3

    @api.depends('start_date','end_date')
    def get_duration(self):
        if self.start_date and self.end_date:
            start_date = str(self.start_date)
            end_date = str(self.end_date)
            d1 = datetime.strptime(start_date, '%Y-%m-%d')
            d2 = datetime.strptime(end_date, '%Y-%m-%d')

            delta = relativedelta(d2, d1)
            self.duration= str(delta.years)+'Year,'+str(delta.months)+'months,'+str(delta.days)+'days'


            # d3 = abs((d1 - d2).days)
            # d5 = abs((d1 - d2).days / 365)
            # d6 = abs((d1 - d2).days / 30)
            # self.duration=str(int(d5)) + ' Years ' + str(int(d6)) + ' Months ' + str(d3) + ' Days'


    @api.depends('duration','payment_period_id')
    def get_charge(self):
        global d3
        if self.member_type.name == 'ABSENTEE':
            for line in self:
                if line.start_date and line.end_date:
                    start_date = str(line.start_date)
                    end_date = str(line.end_date)
                    d1 = datetime.strptime(start_date, '%Y-%m-%d')
                    d2 = datetime.strptime(end_date, '%Y-%m-%d')
                    d3 = abs((d1 - d2).days)
                if line.payment_period_id:
                    price=0
                    product = line.member_type.prod_id
                    for data in product.product_pricing_ids:
                        if data.recurrence_id == line.payment_period_id:
                            price=data.price
                    if line.payment_period_id.name =='Monthly':
                        fee = (d3/30)*price
                        line.absentee_fee = fee
                    elif line.payment_period_id.name =='Quarterly':
                        fee = ((d3/30)*4)*price
                        line.absentee_fee = fee
                    elif line.payment_period_id.name =='Weekly':
                        fee = (d3/7)*price
                        line.absentee_fee = fee
                    elif line.payment_period_id.name =='Daily':
                        fee = d3*price
                        line.absentee_fee = fee
                    elif line.payment_period_id.name =='Yearly':
                        fee = (d3/365)*price
                        line.absentee_fee = fee

        elif self.member_type.name == 'COUNTRY':
            for line in self:
                if line.start_date and line.end_date:
                    start_date = str(line.start_date)
                    end_date = str(line.end_date)
                    d1 = datetime.strptime(start_date, '%Y-%m-%d')
                    d2 = datetime.strptime(end_date, '%Y-%m-%d')
                    d3 = abs((d1 - d2).days)
                if line.payment_period_id:
                    price=0
                    product = line.member_type.prod_id


                    for data in product.product_pricing_ids:
                        if data.recurrence_id == line.payment_period_id:
                            price=data.price
                    line_price = 0
                    line_price= line.name.total_fee

                    if line.payment_period_id.name =='Monthly':
                        fee = (d3/30)*price*line_price
                        line.absentee_fee = fee
                    elif line.payment_period_id.name =='Quarterly':
                        fee = ((d3/30)*4)*price*line_price
                        line.absentee_fee = fee
                    elif line.payment_period_id.name =='Weekly':
                        fee = (d3/7)*price*line_price
                        line.absentee_fee = fee
                    elif line.payment_period_id.name =='Daily':
                        fee = d3*price*line_price
                        line.absentee_fee = fee
                    elif line.payment_period_id.name =='Yearly':
                        fee = (d3/365)*price*line_price
                        line.absentee_fee = fee

        else:
            products = self.member_type.prod_id
            for rec in products:
                self.absentee_fee=rec.list_price


    def _cron_absentee(self):
        template_download_id = self.env.ref("kg_membership.email_template_followup_absentee")
        date_today =datetime.today().date()
        last_date = date_today + timedelta(days=30)
        absente = self.env['member.request'].search([('end_date', '=', last_date)])
        if absente:
            for line in absente:
                msg = '<p>Dear '+str(line.name.member_name)+',</p><br/>'
                msg += 'Renew your Membership from Absentee Membership before ' + str(line.end_date)+'<br/><br/>'
                msg += '<br/><p style=font-size:10px;color:#dee2e6>This is an automated email from odoo ERP</p>'
                email_values = {'email_to': str(line.name.email), 'body_html': msg, }
                mail = line.env['mail.template'].browse(template_download_id.id).send_mail(line.id,
                                                                                           email_values=email_values,
                                                                                           force_send=True)
                msg=_("Renew your Membership before %s")%line.end_date
                line.message_post(body=msg)