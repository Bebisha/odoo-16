# -*- coding: utf-8 -*-
from datetime import datetime

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class JobCard(models.Model):
    _name = 'job.card'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Job Card'
    _order = 'card_seq desc'
    _rec_name = 'card_seq'

    partner_id = fields.Many2one('res.partner', string='Customer', help="Name of the Customer", required=True)
    email = fields.Char(string="Email", help="Email of the Customer", related='partner_id.email', readonly=False)
    phone = fields.Char(string="Phone", help="Phone of the Customer", related='partner_id.phone', readonly=False)
    street = fields.Char(string="Address", help="Address of the Customer", related='partner_id.street', readonly=False)
    card_seq = fields.Char(string='Card Seq', copy=False, readonly=False, index=True, default=lambda self: _('New'))
    document_date = fields.Date(string="Document Date", help="Date", default=fields.date.today())
    date_out = fields.Datetime(string="Date Out", readonly=True)
    date_in = fields.Datetime(string="Date In", default=fields.datetime.now())
    total_time = fields.Float(string='Total Timer')
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle Name', help='Info of the Vehicle')
    vehicle_no = fields.Char(string="Vehicle No", help='Name of the vehicle', related='vehicle_id.license_plate')
    chasis_no = fields.Char(string="Chasis No", help='Chasis No ', related='vehicle_id.vin_sn')
    model_year = fields.Char(string="Model Year", related='vehicle_id.model_year')
    km_in = fields.Float(string="Kilometers In")
    km_out = fields.Float(string="Kilometers Out")
    km_taken = fields.Float(string="Kilometers Taken")
    location_id = fields.Many2one('res.country.state', string='Location of Faults', )
    price_list_id = fields.Many2one('product.pricelist', string='Pricelist')
    move_id = fields.Many2one('account.move', string='Invoice')
    temp_release = fields.Boolean(string='Temp Release From WorkShop', default=False)
    state = fields.Selection(
        selection=[
            ('draft', "Draft"),
            ('in_progress', 'In progress'),
            ('done', 'Done'),
            ('pending', "Pending"),
            ('release', 'Release'),
            ('sale', 'Sales Order'),
            ('cancel', "Cancelled"),
        ], string="State", help='Status of the job card', readonly=True, copy=False, index=True, tracking=3,
        default='draft')
    type = fields.Selection(
        selection=[
            ('internal', 'Internal'),
            ('external', 'External'),
            # ('inspection', 'Inspection')
        ],
        string="Type")
    attachment_id = fields.Many2many('ir.attachment', 'doc_warning_rel', 'doc_id', 'attach_id4',
                                     string="Cannibalization report", help='You can attach the copy of your Report')
    company_id = fields.Many2one('res.company', string="Organization", help='company',
                                 default=lambda self: self.env.company)
    is_job_card = fields.Boolean(string="Is Job Card", default=False)
    is_need_requisition = fields.Boolean(string="Is Requisition", default=False, compute="compute_requisition")
    is_requisition = fields.Boolean(string="Is Requisition", default=False)
    check_requisition = fields.Boolean(string="Is Requisition", default=False, compute="check_is_requisition")

    @api.onchange('card_seq')
    @api.depends('card_seq')
    def check_is_requisition(self):
        if self.card_seq:
            selected_mr = self.env['material.purchase.requisition'].search(
                [('state', '!=', 'cancel'), ('jobcard_number', '=', self.id)])
            if selected_mr:
                self.is_requisition = True
                self.check_requisition = True
            else:
                self.is_requisition = False
                self.check_requisition = False

    fault_report = fields.Many2one('fault.fault', string='Fault Report', help="Fault Report")
    sale_id = fields.Many2one('transport.quotation', string="Sale Order")
    requisition_id = fields.Many2one('material.purchase.requisition', string='Requisition')
    activity = fields.Text(string="Activity")
    other = fields.Text(string="Other")
    complaint_details = fields.Text(string="Complaint Details")
    business_partner_id = fields.Many2one('res.partner', string='Business Partner')
    job_hours_ids = fields.One2many('job.card.timesheet', 'job_id', string='Job Card Hours')
    job_card_dtl = fields.One2many('job.card.dtl', 'job_card_id', string='Job Card Dtl')
    symptoms_note_ids = fields.One2many('symptoms.note.line', 'job_card_id', string="Symptoms Notes")
    hours_consumed_ids = fields.One2many('hours.consumed', 'job_card_id', string='Hours Consumed')
    repairer_id = fields.Many2one('res.users', string="Repairer ")
    hr_repairer_id = fields.Many2one('hr.employee', string="Repairer ", domain=[('is_repairer', '=', True)])
    supervisor_id = fields.Many2one('res.users', string="Supervisor")
    hr_supervisor_id = fields.Many2one('hr.employee', string="Supervisor",domain=[('is_supervisor', '=', True)])
    receive_date = fields.Datetime(string="Received Date")
    remarks = fields.Text(string="Remarks")
    completion_date = fields.Datetime(string="Completion Date", readonly=True)
    is_cannibalisation = fields.Boolean("Is Cannibalisation")
    job_card_ids = fields.One2many('job.card', 'related_job_card_id')
    related_job_card_id = fields.Many2one('job.card', 'Related Job card', domain=[('is_cannibalisation', '=', False)])
    invoice_ids = fields.One2many('account.move', 'job_card_id', string='Invoice')
    invoice_count = fields.Integer(compute='compute_count')
    department_res_id = fields.Many2one('hr.department', string="Department Responsible")
    reason_for_requisition = fields.Text(string="Reason For Requisition")
    branch_id = fields.Many2one('res.branch', string='Branch', store=True)
    requisition_emp_id = fields.Many2one('hr.employee', string="Requisition Employee")


    @api.onchange('branch_id')
    def onchange_branch_id(self):
        return {
            'domain': {
                'branch_id': [
                    ('company_id', 'in', self.env.companies.ids),
                ]
            }
        }

    @api.depends('job_card_dtl.product_id')
    def compute_requisition(self):
        """ Compute to check is it need Requisition"""
        self.is_need_requisition = False
        for rec in self:
            for line in rec.job_card_dtl:
                if line.product_id and rec.type in ('internal', 'inspection'):
                    rec.is_need_requisition = True

    @api.model_create_multi
    def create(self, vals_list):
        """Function for create sequence"""
        for vals in vals_list:
            if vals.get('card_seq', 'New') == 'New':
                vals['card_seq'] = self.env['ir.sequence'].next_by_code(
                    'job.sequence') or 'New'
        return super(JobCard, self).create(vals_list)

    def action_done(self):
        """ Button action for Confirm Button"""
        if self.is_need_requisition:
            if self.requisition_id.state == 'done':
                self.state = 'done'
                self.completion_date = datetime.today()
                self.date_out = datetime.today()

                if self.fault_report:
                    self.fault_report.state = 'done'
                    state = self.env['fleet.vehicle.state'].search([('is_available', '=', True)])
                    self.vehicle_id.state_id = state
            else:
                raise ValidationError("MR isn't closed.So Job card can't be closed")

        else:
            self.state = 'done'
            self.completion_date = datetime.today()
            self.date_out = datetime.today()
            if self.fault_report:
                self.fault_report.state = 'done'
                state = self.env['fleet.vehicle.state'].search([('is_available', '=', True)])
                self.vehicle_id.state_id = state

    def action_confirm(self):
        if self.fault_report:
            self.state = 'in_progress'
        else:
            raise ValidationError("There is no Fault Report for this Job card")

    def action_cancel(self):
        """ Button Action for Cancel Button"""
        self.state = 'cancel'
        if self.fault_report:
            self.fault_report.state = 'cancel'
        # fault = self.env['fault.fault'].search([('fault_report', '=', self.id)])
        # fault.state = 'cancel'

    def action_reset(self):
        """ Button Action for Reset to Draft Button"""
        self.state = 'draft'
        self.completion_date = False
        self.date_out = False
        if self.fault_report:
            self.fault_report.state = 'draft'
            state = self.env['fleet.vehicle.state'].search([('is_vor', '=', True)])
            self.fault_report.vehicle_id.state_id = state

    def action_sale(self):
        """ Button Action for create sale order"""
        for rec in self:
            if rec.job_card_dtl:
                sale = self.env['transport.quotation'].create({
                    'partner_id': self.partner_id.id,
                    'type': 'project',
                    'job_sale': True,
                    'line_ids': [
                        (0, 0, {
                            'name': val.name,
                            'price_unit': val.price_unit,
                            'product_id': val.product_id.id,

                        }) for val in rec.job_card_dtl
                    ]

                })
                self.state = 'sale'
                self.sale_id = sale.id
                return {
                    'type': 'ir.actions.act_window',
                    'name': 'Quotations',
                    'view_mode': 'form',
                    'res_model': 'transport.quotation',
                    'res_id': sale.id
                }
            else:
                raise ValidationError("Need to fill the Parts details lines")

    def create_requisition_jc(self):
        for rec in self:
            requisition_lines = []
            for line in rec.job_card_dtl:
                # if line.product_id:
                requisition_lines.append((0, 0, {
                    'description': line.description,
                    'price_unit': line.price_unit,
                    'product_id': line.product_id.id if line.product_id else False,
                    'qty': line.qty,
                    'jc_qty': line.qty,
                }))
                line.uom_id = line.product_id.uom_id.id
                line.description = line.product_id.name
                product_onhand = self.env['product.product'].search(
                    [('id', '=', line.product_id.id)]).qty_available
                if line.qty > product_onhand:
                    rec.requisition_id.requisition_line_ids.is_not_available = True

            requisition = self.env['material.purchase.requisition'].create({
                'vehicle_id': self.vehicle_id.id,
                'department_res_id': self.department_res_id.id,
                'reason_for_requisition': self.reason_for_requisition,
                'requisition_line_ids': requisition_lines,
                'jobcard_number': rec.id,
                'branch_id': self.branch_id.id,
                'employee_id': self.requisition_emp_id.id

            })
            rec.is_requisition = True
            rec.is_need_requisition = False
            rec.requisition_id = requisition.id
            rec.requisition_id.is_employee_required = True
            return {
                'type': 'ir.actions.act_window',
                'name': 'Requisition',
                'view_mode': 'form',
                'res_model': 'material.purchase.requisition',
                'res_id': requisition.id,
                'context': {'default_jobcard_number': self.id}

            }

    def action_sale_orders(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Sales Order',
            'view_mode': 'form',
            'res_model': 'transport.quotation',
            'res_id': self.sale_id.id,
        }

    def action_requisitions(self):
        self.ensure_one()
        if not self.requisition_id:
            self.create_requisition_jc()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Requisition',
            'view_mode': 'form',
            'res_model': 'material.purchase.requisition',
            'res_id': self.requisition_id.id,
        }

    def action_release(self):
        """ Button Action for Release Button"""
        if self.vehicle_id:
            state_id = self.env['fleet.vehicle.state'].search([('is_available', '=', True)])
            self.vehicle_id.state_id = state_id
            self.state = 'release'
            if self.fault_report:
                self.fault_report.state = 'release'

    def action_invoice(self):
        """ Button Action for Invoice Button"""
        invoice = self.env['account.move'].create({
            'partner_id': self.partner_id.id,
            'move_type': 'out_invoice',
            'invoice_line_ids': [
                (0, 0, {
                    'name': val.name,
                    'price_unit': val.price_unit,
                    'product_id': val.product_id.id,

                }) for val in self.job_card_dtl
            ]
        })

        self.write({
            'invoice_ids': [(4, invoice.id)]
        })

    #
    def get_invoices(self):
        """ Button Action for Invoice Smart Button"""
        self.ensure_one()

        return {
            'type': 'ir.actions.act_window',
            'name': 'Invoice',
            'view_mode': 'tree',
            'res_model': 'account.move',
            'domain': [('id', 'in', self.invoice_ids.ids)],

        }

    def compute_count(self):
        for record in self:
            record.invoice_count = self.env['account.move'].search_count(
                [('id', 'in', self.invoice_ids.ids)])

    def action_material_issue(self):
        self.ensure_one()
        internal_picking_ids = self.env['stock.picking'].search(
            [('requisition_picking_id', '=', self.requisition_id.id)]).filtered(
            lambda p: p.picking_type_id.code == 'internal')
        return {
            'name': 'Internal Picking',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree,form',
            'res_model': 'stock.picking',
            'domain': [('id', 'in', internal_picking_ids.ids)],
        }


class JobCardTimesheet(models.Model):
    _name = 'job.card.timesheet'
    _description = 'Job Hours'

    date = fields.Date(string='Date', default=fields.date.today())
    time_start = fields.Datetime(string='Time Start')
    time_stop = fields.Datetime(string='Time Stop')
    actual_hours = fields.Float(string='Actual Time Taken', compute='compute_actual_hours')
    job_id = fields.Many2one('job.card', string='Job Details')
    description = fields.Text(string='Description')

    @api.depends('time_start', 'time_stop')
    def compute_actual_hours(self):
        self.actual_hours = 0.0
        for rec in self:
            if rec.time_start and rec.time_stop:
                time_difference = rec.time_stop - rec.time_start
                hours = time_difference.total_seconds() / 3600
                rec.actual_hours = hours


class JobCardDtl(models.Model):
    _name = 'job.card.dtl'
    _description = 'Job Card Details'

    product_id = fields.Many2one('product.product', string='Product')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)
    company_id = fields.Many2one('res.company', string="Company", help='company',
                                 default=lambda self: self.env.company)
    job_card_id = fields.Many2one('job.card', string='Job Details')
    qty = fields.Float(string="Quantity", default='1.0')
    name = fields.Char(string="Product Description", related='product_id.default_code')
    price_unit = fields.Monetary(string="Unit Price", readonly=False)
    sub_total = fields.Monetary(string="SubTotal", compute='_compute_amount_total')
    uom_id = fields.Many2one('uom.uom', string='UOM', readonly=False)
    description = fields.Char(string='Description')
    received_qty = fields.Float(string="Received Quantity", default='0.0', readonly=True)
    receive_date = fields.Date(string="Received Date", readonly=True)

    @api.depends('product_id', 'price_unit', 'qty')
    def _compute_amount_total(self):
        self.sub_total = False
        for rec in self:
            rec.sub_total = rec.qty * rec.price_unit

    @api.onchange('product_id', 'qty')
    def onchange_price(self):
        self.price_unit = False
        for line in self:
            price = line.product_id.lst_price
            line.price_unit = price


class HoursConsumed(models.Model):
    _name = 'hours.consumed'
    _description = 'Hours Consumed'

    issue = fields.Char(string="Issue")
    start_date = fields.Date(string="Start Date")
    end_date = fields.Date(string="End Date")
    hours = fields.Float(string="Hours")
    status = fields.Selection(
        selection=[
            ('draft', "To Start"),
            ('ongoing', 'Ongoing'),
            ('done', 'Done'),
            ('pending', "Pending"),
            ('cancel', "Cancelled"),
        ],
        string="Status", help='Status of the Symptoms', )
    fixed_by_id = fields.Many2one('res.users', string="Fixed By")
    fixedby_emp_id = fields.Many2one('hr.employee', string="Fixed By")
    priority = fields.Selection([
        ('0', 'Normal'),
        ('1', 'Low'),
        ('2', 'High'),
        ('3', 'Very High')], string="Priority", default='1', help="Priority for the Job ")
    job_card_id = fields.Many2one('job.card', string='Job Details')
