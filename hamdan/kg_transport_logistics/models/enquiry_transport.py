# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from random import randint

from odoo.exceptions import ValidationError


class Enquiry(models.Model):
    _name = 'enquiry.transport'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Transport Enquiry'
    _order = "enq_seq desc"
    _rec_name = 'opportunity'

    partner_id = fields.Many2one('res.partner', string='Customer', help="Name of the Customer")
    email = fields.Char(string="Email", help="Email of the Customer", related='partner_id.email', readonly=False)
    phone = fields.Char(string="Phone", help="Phone of the Customer", related='partner_id.phone', readonly=False)
    opportunity = fields.Char(string="Opportunity", required=True, help="Product to invoice", compute="_compute_name",
                              inverse="_inverse_name",
                              readonly=False, )
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)
    expected_revenue = fields.Monetary(string="Expected Revenue", help='Revenue expected from this enquiry',
                                       currency_field='currency_id')
    probability = fields.Float(string="Probability", help='Probability for the conversion to Sale Order')
    sales_person = fields.Many2one('res.users', string="Organization", help='Sales Person related to this enquiry',
                                   default=lambda self: self.env.user, )
    expected_closing = fields.Date(string="RFQ/Tender Closing", help='RFQ/Tender closing for the enquiry')
    priority = fields.Selection([
        ('0', 'Normal'),
        ('1', 'Low'),
        ('2', 'High'),
        ('3', 'Very High')], string="Priority", default='1', help="Priority for the enquiry")
    tag_ids = fields.Many2many('enquiry.tag', string='Tags', help='Tags related to the Enquiry')
    company_id = fields.Many2one('res.company', string="Company", help='company',
                                 default=lambda self: self.env.company)
    internal_note = fields.Html(string='Internal Note', help='Description related to the enquiry')
    enq_seq = fields.Char(string='Enq Seq', copy=False,
                          readonly=False,
                          index=True, default=lambda self: _('New'))
    vehicle_category_ids = fields.Many2many('fleet.vehicle.model.category', string="Vehicle Category")
    state = fields.Selection(
        selection=[
            ('draft', "Draft"),
            ('done', 'Done'),
            ('won', 'Won'),
            ('lost', 'Lost'),
            ('sale', "Quotation"),
            ('cancel', "Cancelled"),
        ],
        string="State", help='Status of the enquiry',
        readonly=True, copy=False, index=True,
        tracking=3,
        default='draft')
    # type = fields.Selection(
    #     selection=[
    #         ('trip', 'Trip'),
    #         ('monthly_hire', 'Monthly Hire'),
    #         ('rig or hoist', 'Rig or Hoist')],
    #     string="Type", required=True, )
    location_id = fields.Many2one('res.country.state', string='Departure', help='From Location')
    location_dest_id = fields.Many2one('res.country.state', string="Arrival", help='To Location')
    current_loc_id = fields.Many2one('journey.location', string="Place of Report", help='Current Location')
    stop_location_id = fields.Many2many('res.country.state', string="Stops (if any)",
                                        help='Location of Intermediate Stops')
    sale_id = fields.Many2one('transport.quotation', string="Sale Order")
    sale_count = fields.Integer(string='Sale Count')
    notes = fields.Text(string='Description', help='Details About the enquiry')
    call_out_job = fields.Boolean(string="Call Out Job")
    date = fields.Date(string="Date Required", help='Required date')
    doc_date = fields.Date(string="Customer Document Date", help='date of the Document')
    doc_type = fields.Binary(string="Document Type", help='Attach the required document', attachment=True)
    doc_no = fields.Char(string='Customer Document No', help='Document Number or reference number')
    business_partner_id = fields.Many2one('res.partner', string='Business Partner')
    service_job_ids = fields.One2many('service.job', 'enq_id', string='Service Job')
    enquiry_type_id = fields.Many2one('service.type', string='Type', required=True)
    lost_reason = fields.Char(string='Lost Reason')
    quotation_status = fields.Char(string='Quotation Status')

    @api.model_create_multi
    def create(self, vals_list):
        """Function for create sequence"""
        for vals in vals_list:
            if vals.get('enq_seq', 'New') == 'New':
                vals['enq_seq'] = self.env['ir.sequence'].next_by_code(
                    'enquiry.sequence') or 'New'
        return super(Enquiry, self).create(vals_list)

    @api.depends('partner_id', 'opportunity')
    def _compute_name(self):
        """ compute for name of enquiry"""
        for enquiry in self:
            if not enquiry.opportunity:
                if not enquiry.opportunity and enquiry.partner_id and enquiry.partner_id.name:
                    enquiry.opportunity = '%s - %s' % (enquiry.partner_id.name, enquiry.enq_seq)

    def _inverse_name(self):
        pass

    def action_done(self):
        """ Button Action for Confirm Button"""
        self.state = 'done'

    def action_cancel(self):
        """ Button Action for Cancel Button"""
        self.state = 'cancel'

    def action_reset(self):
        """ Button Action for Reset to Draft Button"""
        self.state = 'draft'
        self.lost_reason = False

    def action_sale(self):
        """ function for create sale order from new quotation button"""
        for rec in self:
            sale = self.env['transport.quotation'].create({
                'partner_id': rec.partner_id.id,
                'enquiry_sale': True,
                'quotation_type_id': rec.enquiry_type_id.id,
                'enquiry_id': rec.id,
                'enquiry_number': rec.display_name,
            })
            rec.state = 'sale'
            rec.sale_id = sale
            rec.sale_count = len(sale)
            state = sale.state
            self.quotation_status = state
            return {
                'type': 'ir.actions.act_window',
                'name': 'Quotation',
                'view_mode': 'form',
                'res_model': 'transport.quotation',
                'res_id': self.sale_id.id,

            }

    def action_sales_orders(self):
        """ function for sale Order"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Quotation',
            'view_mode': 'form',
            'res_model': 'transport.quotation',
            'res_id': self.sale_id.id,

        }

    def action_won(self):
        """ Button Action for Won Button"""
        self.state = 'won'

    def action_lost(self):
        """Returning a PopUp"""
        return {
            'type': 'ir.actions.act_window',
            'name': 'Lost Reason',
            'view_mode': 'form',
            'res_model': 'lost.reason',
            'target': 'new'
        }


class EnquiryTag(models.Model):
    _name = "enquiry.tag"
    _description = "Enquiry Tag"

    def _get_default_color(self):
        return randint(1, 11)

    name = fields.Char('Tag Name', required=True, translate=True)
    color = fields.Integer('Color', default=_get_default_color)

    _sql_constraints = [
        ('name_uniq', 'unique (name)', "Tag name already exists !"),
    ]


class ServiceJob(models.Model):
    _name = 'service.job'
    _rec_name = 'partner_id'
    _description = 'Service Job'

    partner_id = fields.Many2one('res.partner', string='Customer', help="Name of the Customer")
    sequence = fields.Integer(default=10)
    enq_id = fields.Many2one('enquiry.transport', string='Enquiry')
    company_id = fields.Many2one('res.company', string="Organization", help='company',
                                 default=lambda self: self.env.company)
    activity = fields.Char(string='Activity')
    service_type_id = fields.Many2one('service.type', string='Service Type')
    no_of_vehicle = fields.Integer(string="No: of Vehicles")
    uom_id = fields.Many2one('uom.uom', string="UOM")
    price_total = fields.Monetary(string="Price Total")
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)


class ServiceType(models.Model):
    _name = 'service.type'
    _description = 'Service Type'

    name = fields.Char(string='Service Type', help='Type of the Service')
