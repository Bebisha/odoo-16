import base64
import io
from datetime import datetime, date
from math import trunc

from odoo import api, fields, models, _, _lt
from odoo.exceptions import ValidationError, AccessError
import json
from odoo.tools import date_utils
from odoo.tools.populate import compute

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter
from io import BytesIO

try:
    from base64 import encodebytes
except ImportError:
    from base64 import encodestring as encodebytes


class ProjectTask(models.Model):
    _inherit = "project.task"

    estimation_item_line_id = fields.Many2one('crm.estimation.category.line')
    task_weightage = fields.Float("Weightage")
    task_completion = fields.Float("Task Completion")
    sub_task_comp = fields.Float("Task Completion")
    sub_task_weightage = fields.Float("Task Completion")
    is_child = fields.Boolean('Is Child', compute='compute_parent_read_only', store=True)
    task_type = fields.Selection([('variation', 'Variation'), ('main', 'Main')])
    sale_id = fields.Many2one('sale.order')

    @api.depends('parent_id')
    def compute_parent_read_only(self):
        for task in self:
            if task.parent_id == True:
                task.is_child = True

    # @api.depends('child_ids')
    # def compute_sub_task_completion(self):
    #     for task in self:
    #
    #         if task.child_ids:
    #             subtask_lenth = len(task._get_all_subtasks())
    #
    #             task_com = 0
    #             no_of_task = subtask_lenth
    #
    #             sub_tasks = self.env['project.task'].sudo().search([('parent_id', '=', task.id)])
    #             for tsk in sub_tasks:
    #                 task_com += ((tsk.task_completion) / 100 / no_of_task) * 100
    #
    #             task.sub_task_comp = task_com
    #             # task.write({'task_completion': task_com})
    #
    #         # else:
    #         #     # task.task_completion = 0.0
    #         #     task.sub_task_comp = 0.0

    def write(self, vals):
        """
            checking weightage
        """
        if 'task_weightage' in vals.keys():
            if self.parent_id:
                if self.parent_id.task_weightage == 0:
                    raise ValidationError("Please specify parent task weightage first.")
                else:
                    sum = 0
                    for ch in self.parent_id.child_ids:
                        if ch == self:
                            sum += vals.get('task_weightage') * 100
                        else:
                            sum += ch.task_weightage * 100
                    if sum > 100:
                        raise ValidationError("Total child task weightage should not exceed 100%")
        if 'task_completion' in vals.keys():
            if self.task_weightage == 0:
                raise ValidationError("Please specify task weightage first.")
            if self.parent_id:
                sum = 0
                for ch in self.parent_id.child_ids:
                    if ch == self:
                        sum += (ch.task_weightage / 100) * (vals.get('task_completion') * 100)
                    else:
                        sum += (ch.task_weightage / 100) * (ch.task_completion * 100)
                self.parent_id.task_completion = sum

        return super(ProjectTask, self).write(vals)

    # @api.depends('child_ids')
    # def compute_sub_task_weightage(self):
    #     for task in self:
    #         if task.child_ids:
    #             subtask_lenth = len(task._get_all_subtasks())
    #             task_com = 0
    #             no_of_task = subtask_lenth
    #             sub_tasks = self.env['project.task'].sudo().search([('parent_id', '=', task.id)])
    #             for tsk in sub_tasks:
    #                 task_com += ((tsk.task_weightage) / 100 / no_of_task) * 100
    #
    #             task.sub_task_weightage = task_com
    #             task.write({'task_weightage': task_com})

    #
    # else:
    #     # task.task_completion = 0.0
    #     task.sub_task_weightage = 0.0

    @api.constrains('task_weightage', 'child_ids')
    def validate_subtask_weightage(self):
        # project = self.env['project.project'].sudo().search(
        #     [('id', '=', self.project_id.id), ('task_ids', '!=', self.child_ids.ids)])
        # for tsk in project.task_ids.child_ids.ids:
        tasks = self.env['project.task'].sudo().search(
            [('project_id', '=', self.project_id.id), ('parent_id', '!=', False)])
        for task in tasks:
            task_weightage_sum = sum(tasks.mapped('task_weightage'))

            task_weightage_sum *= 100

            # if task_weightage_sum > 100:
            #     raise ValidationError("Total Subtask Weightage Percentage exceeded...")
            if task.task_completion > 100:
                raise ValidationError(_('Amount Exceeded.Possible Upto 100%'))

    # @api.constrains('task_weightage')
    # def validate_task_weightage(self):
    #
    #     tasks = self.env['project.task'].sudo().search(
    #         [('project_id', '=', self.project_id.id), ('parent_id', '=', False)])
    #     for task in tasks:
    #         task_weightage_sum = sum(tasks.mapped('task_weightage'))
    #         task_weightage_sum *= 100
    #         if task_weightage_sum > 100:
    #             raise ValidationError("Total Weightage Percentage exceeded...")
    #         if task.task_completion > 100:
    #             raise ValidationError(_('Amount Exceeded.Possible Upto 100%'))

    def action_sub_task(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Sub Tasks',
            'view_mode': 'tree',
            'res_model': 'project.task',
            'domain': [('id', 'child_of', self.id), ('id', '!=', self.id)],
        }

    def action_parent_task(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Sub Tasks',
            'view_mode': 'form',
            'res_model': 'project.task',
            'res_id': self.id,
        }


class Project(models.Model):
    _inherit = "project.project"

    estimation_id = fields.Many2one('crm.estimation')
    category_line_ids = fields.One2many('estimation.category.line', 'project_id', copy=True)
    variation_category_line_ids = fields.One2many('estimation.category.line', 'vari_project_id', copy=True)
    count_received = fields.Integer(compute='_get_received_count')
    purchase_details_ids = fields.One2many('purchase.order', 'project_rel_id', string="Purchase Details",
                                           domain=lambda self: [('state', '!=', 'cancel')])
    is_purchase = fields.Boolean(string="Is Purchase", default=False, compute='compute_is_purchase')
    mobilization_ids = fields.One2many('mobilization.expense.line', 'parent_id', string="Mobilization Expense")
    total_project_value = fields.Float(string="Total Invoice Value", compute='compute_total_expense')
    total_amount_received = fields.Float(string="Total Amount Received", compute='compute_total_expense')
    outstanding_amount = fields.Float(string=" Invoice Outstanding Amount", compute='compute_total_expense')
    total_expense_open_liability = fields.Float(string="Total Expense + Open Liability",
                                                compute='compute_total_expense')
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)
    sequence_import = fields.Char("Project Number")
    total_project_value_import = fields.Float(string="Total Project Value import")
    project_value = fields.Float(string="Total Project Value", compute='compute_project_value', store=True)
    total_variation_value = fields.Float(string="Total Variation Value", store=True, compute='compute_total_expense')
    amount_paid = fields.Float(string="Amount Paid(Import)")
    total_paid = fields.Float(string="Total Paid", )
    project_completion = fields.Float("Project Completion", compute='compute_project_completion', store=True)
    total_expenses = fields.Float(string="Total Expense", compute='compute_profit')
    total_expense = fields.Float(string="Other Debt", compute='compute_total_expense')
    # open_liability = fields.Float(string="Open Liability", compute='_compute_open_liability')
    open_liability = fields.Float(string="Open Liability", compute='_compute_open_liability')
    task_id = fields.Many2one('project.task')
    project_task_count = fields.Integer(compute='compute_task_count')
    # total_sub = fields.Float('Sub Total', compute='compute_sum_subtotal', store=True)
    var_total_sub = fields.Float('Var Sub Total')
    labour_cost = fields.Float('Labour Cost')
    compute_var_total_sub = fields.Boolean('Com Var Sub Total', compute='_compute_sum_var_total')
    total_grand = fields.Float('Grand Total', compute='_compute_grand_total')

    # Account section fields
    total_project_values = fields.Float(string='Project Value',  compute='compute_report_values')
    invoice_amount = fields.Float(string='Invoiced Amount',  compute='compute_report_values')
    remaining_amount_to_invoice = fields.Float(string='Remaining Amount to Invoice',
                                               compute='compute_report_values')
    total_payment_received = fields.Float(string='Payment Received',  compute='compute_report_values')

    total_variation_values = fields.Float(string='Total Variation Value',store=True,  compute='compute_report_values')
    variation_invoice_amount = fields.Float(string='Variation Invoiced Amount',
                                            compute='compute_total_expense')
    variation_balance_amount = fields.Float(string='Remaining Amount(variation)',
                                            compute='compute_total_expense')
    variation_payment_amount = fields.Float(string='Payment Received(variation)',
                                            compute='compute_total_expense')

    gross_profit = fields.Float(string='Gross Profit',
                                compute='compute_profit' )
    net_profit = fields.Float(string='Net Profit',
                              compute='compute_profit' )

    # task_count_ids = fields.Many2many('project.task')
    state = fields.Selection(selection=[
        ('active', 'Active'),
        ('close', 'Closed'),
    ], string='Status', required=True, readonly=True, copy=False,
        tracking=True, default='active')

    variation_outstanding_amount = fields.Float(string='Variation Outstanding Amount', store=True,
                                                compute='compute_total_expense')
    total_outstanding = fields.Float(string='Total Outstanding', store=True, compute='compute_total_expense')
    vendor_payments = fields.Float(string="Vendor Payments", store=True, compute='compute_vendor_payments')
    project_team_user_ids = fields.Many2many('res.users', string='Project Team')

    sort_name = fields.Char('Sort Name', compute='compute_name_sort', readonly=False)
    sort_name_rel = fields.Char('Sort Name', )
    total_sub = fields.Float('Sub Total')
    compute_total = fields.Boolean('Compute Total', compute='compute_sum_subtotal')

    project_year = fields.Integer(string='Project Year', compute='_compute_project_sequence_parts', store=True,
                                  index=True)
    project_code = fields.Char(string='Project Code', compute='_compute_project_sequence_parts', store=True, index=True)

    @api.depends('sequence_import')
    def _compute_project_sequence_parts(self):
        for record in self:
            parts = record.sequence_import.split(
                '/') if record.sequence_import and '/' in record.sequence_import else []
            if len(parts) == 2:
                record.project_code = parts[0]
                try:
                    record.project_year = int(parts[1])
                except ValueError:
                    record.project_year = 0
            else:
                record.project_code = ''
                record.project_year = 0

    @api.depends('category_line_ids.sub_total')
    @api.onchange('category_line_ids.sub_total')
    def compute_sum_subtotal(self):
        for rec in self:
            total_sub = sum(rec.category_line_ids.mapped('sub_total'))
            rec.total_sub = float(f"{total_sub:.2f}")
            rec.compute_total = True

    @api.depends('total_sub', 'var_total_sub')
    def _compute_grand_total(self):
        """ compute, grand total: category + variation """
        for project in self:
            grand = sum(project.category_line_ids.mapped('sub_total')) + sum(
                project.variation_category_line_ids.mapped('sub_total'))
            project.total_grand = float(f"{grand:.2f}") if grand else 0.0

    @api.depends('variation_category_line_ids.sub_total')
    @api.onchange('variation_category_line_ids.sub_total')
    def _compute_sum_var_total(self):
        """ compute, variation subtotal """
        for project in self:
            total = sum(project.variation_category_line_ids.mapped('sub_total'))
            project.var_total_sub = float(f"{total:.2f}") if total else 0.0
            project.compute_var_total_sub = True

    def update_sort_name(self):
        project = self.env['project.project'].search([])
        for rec in project:
            if rec.sort_name:
                rec.write({
                    'sort_name_rel': rec.sort_name
                })

    # @api.model
    # def create(self, vals):
    #     if '-' in vals['name']:
    #         sort_name = vals['name'].split('-')[0]
    #     else:
    #         sort_name = False
    #     vals['sort_name_rel'] = sort_name
    #     return super(Project, self).create(vals)

    # def write(self, vals):
    #     res = super(Project, self).write(vals)
    #     vals['sort_name_rel'] = self.sort_name
    # #
    # #     # self.sort_name_rel = self.sort_name,
    #     return res
    # @api.onchange('name')
    # def onchange_sorting(self):
    #     if self.sort_name:
    #         self.write({
    #             'sort_name_rel': self.sort_name
    #         })

    # for rec in self:
    #     rec.sort_name_rel = rec.sort_name

    # @api.depends('name')
    def compute_name_sort(self):
        for rec in self:
            if '-' in rec.name:
                sort_name = rec.name.split('-')[0]
            else:
                sort_name = False

            rec.sort_name = sort_name
            rec.sort_name_rel = sort_name

    # def compute_sum_subtotal(self):
    #     print('hello')
    #     for rec in self:
    #         total_sub = sum(rec.category_line_ids.mapped('sub_total'))
    #         rec.total_sub = float(f"{total_sub:.2f}")

    def button_close(self):
        self.write({'state': 'close'})

    @api.depends('sale_line_id', 'task_ids.task_weightage', 'task_ids.task_completion')
    def compute_project_completion(self):
        for project in self:
            task_com = 0
            pro_task = self.env['project.task'].sudo().search(
                [('project_id', '=', project.id), ('id', 'not in', project.task_ids.child_ids.ids)])
            for task in pro_task:
                task_com += (task.task_weightage * task.task_completion)
            project.project_completion = task_com * 100

    @api.depends('sale_order_id')
    def compute_project_value(self):
        for line in self:
            # items = line.category_line_ids.item_line_ids
            # line.project_value = sum(line.category_line_ids.mapped('budget_tot'))
            line.project_value = line.sale_order_id.amount_untaxed

    def create_invoice_from_project(self):
        self.ensure_one()
        action = self.env["ir.actions.actions"]._for_xml_id("kg_crm.action_view_project_invoice_wizard")
        action['context'] = {
            'default_project_id': self.id,

        }
        action['domain'] = [('project_id', '=', self.id)]
        return action

    @api.depends('purchase_details_ids')
    def compute_vendor_payments(self):
        for project in self:
            project.vendor_payments = sum(po.amount_total for po in project.purchase_details_ids if po.state == 'done')

    @api.depends('category_line_ids.sub_total')
    @api.onchange('category_line_ids.sub_total')
    def compute_report_values(self):
        for project in self:
            total_project_value = sum(project.category_line_ids.mapped('sub_total')) or 0.0
            invoice_amount = sum(
                invoice.amount_total
                for invoice in project.estimation_id.sale_id.invoice_ids
                if invoice.state in ['posted', 'open']
            )
            remaining_amount_to_invoice = total_project_value - invoice_amount

            total_payment_received = sum(
                invoice.amount_total - invoice.amount_residual
                for invoice in project.estimation_id.sale_id.invoice_ids
            )


            project.total_project_values = total_project_value
            project.invoice_amount = invoice_amount
            project.remaining_amount_to_invoice = remaining_amount_to_invoice
            project.total_payment_received = total_payment_received


    @api.depends('purchase_details_ids')
    def compute_total_expense(self):
        sale_orders = self.env['sale.order'].search([('estimation_id', 'in', self.variation_ids.ids)])
        total_vartn_val = sum(sale_orders.invoice_ids.mapped('amount_total'))
        total_vartn_out = sum(sale_orders.invoice_ids.mapped('amount_residual_signed'))
        total_variation_value = sum(self.variation_category_line_ids.mapped('sub_total')) or 0.0
        variation_invoice_amount = sum(
            invoice.amount_total
            for so in sale_orders
            for invoice in so.invoice_ids
            if invoice.state in ['posted', 'open']
        )
        variation_payment_amount = sum(
            invoice.amount_total - invoice.amount_residual
            for so in sale_orders
            for invoice in so.invoice_ids
        )
        variation_balance_amount = total_variation_value - variation_invoice_amount

        for i in self:
            sales = i.sale_order_id
            invoice = sales.mapped('invoice_ids')
            total_pv = 0
            total_out_amt = 0
            for inv in invoice:
                total_pv += inv.amount_total
                total_out_amt += inv.amount_residual_signed
            i.total_project_value = total_pv
            i.outstanding_amount = total_out_amt
            # i.total_variation_value = total_vartn_val
            i.total_variation_values = total_variation_value
            i.variation_outstanding_amount = total_vartn_out
            i.total_outstanding = total_out_amt + total_vartn_out
            i.total_amount_received = total_pv + total_vartn_val - i.total_outstanding
            i.variation_invoice_amount = variation_invoice_amount
            i.variation_balance_amount = variation_balance_amount
            i.variation_payment_amount = variation_payment_amount



            if i.purchase_details_ids:
                paid_amount = sum(i.purchase_details_ids.mapped('paid_amount'))
                balance_amount = sum(i.purchase_details_ids.mapped('balance_amount'))
                if i.mobilization_ids:
                    expense_amount = sum(i.mobilization_ids.mapped('amount'))
                else:
                    expense_amount = 0.00
                i.total_expense_open_liability = paid_amount + abs(balance_amount) + expense_amount
                i.total_paid = paid_amount
                i.total_expense = expense_amount
            else:
                if i.mobilization_ids:
                    expense_amount = sum(i.mobilization_ids.mapped('amount'))
                else:
                    expense_amount = 0.00
                i.total_expense_open_liability = expense_amount
                i.total_paid = 0
                i.total_expense = expense_amount

    @api.depends('purchase_details_ids')
    def _compute_open_liability(self):
        for record in self:
            if record.purchase_details_ids:
                balance_amount = sum(record.purchase_details_ids.mapped('balance_amount'))
            else:
                balance_amount = 0.0

            record.open_liability = abs(balance_amount)

    # @api.depends('purchase_details_ids', 'mobilization_ids')
    # def _compute_total_expense_amount(self):
    #     for record in self:
    # if record.purchase_details_ids:
    #     paid_amount = sum(record.purchase_details_ids.mapped('paid_amount'))
    #     balance_amount = sum(record.purchase_details_ids.mapped('balance_amount'))
    # else:
    #     paid_amount = 0.0
    #     balance_amount = 0.0

    # if record.mobilization_ids:
    #     expense_amount = sum(record.mobilization_ids.mapped('amount'))
    # else:
    #     expense_amount = 0.0
    #
    # record.total_expense = expense_amount

    @api.depends('total_grand','vendor_payments','total_expense','labour_cost','purchase_details_ids')
    def compute_profit(self):
        for project in self:
            tot_vendor_payments=sum(po.amount_total for po in project.purchase_details_ids if po.state == 'done')
            project.total_expenses = tot_vendor_payments + project.total_expense
            project.gross_profit = project.total_grand - (project.vendor_payments+project.total_expense)
            project.net_profit = project.gross_profit - project.labour_cost


    @api.depends('estimation_id')
    def compute_is_purchase(self):
        for i in self:
            if i.estimation_id:
                po = i.env['purchase.order'].search([('estimation_id', '=', i.estimation_id.id)])
                po.write({'project_rel_id': i.id})
                if po:
                    i.is_purchase = True
                else:
                    i.is_purchase = False
            else:
                i.is_purchase = False

    def _get_received_count(self):
        for rec in self:
            pick = self.env['stock.picking'].search([('project_id', '=', rec.id)])
            rec.count_received = len(pick)

    def action_view_receive_product(self):
        """view receive product"""
        action = self.env.ref("stock.action_picking_tree_ready").sudo().read()[0]
        action["domain"] = [('project_id', '=', self.id)]
        return action

    def action_receive_product(self):
        """Receive product for the project"""
        company = self.env.company.id
        dest_location_id = self.env['stock.location'].search(
            [('company_id', '=', company), ('usage', '=', 'production')], limit=1).id
        stock_picking_type = self.env['stock.picking.type'].search(
            [('company_id', '=', company), ('code', '=', 'internal')], limit=1)
        if len(stock_picking_type) == 0:
            raise ValidationError(("Please Enable location from settings"))
        return {
            'name': _('Internal Transfer'),
            'view_mode': 'form',
            'res_model': 'stock.picking',
            'view_id': self.env.ref('stock.view_picking_form').id,
            'context': {'default_location_dest_id': dest_location_id, 'default_picking_type_id': stock_picking_type.id,
                        'project_transfer': True, 'default_origin': 'Project:' + self.name,
                        'default_project_id': self.id},
            'type': 'ir.actions.act_window',
        }

    def project_update_view_action(self):
        return {
            'name': _('Project'),
            'view_mode': 'form',
            'res_model': 'project.project',
            'view_id': self.env.ref('project.edit_project').id,
            'type': 'ir.actions.act_window',
            'res_id': self.id,
        }

    def _get_stat_buttons(self):
        buttons = super(Project, self)._get_stat_buttons()
        all_purchase_orders = self.env['purchase.order'].search([('estimation_id', '=', self.estimation_id.id)])
        buttons.append({
            'icon': 'dollar',
            'text': _lt('Purchase Orders'),
            'number': len(all_purchase_orders),
            'action_type': 'object',
            'action': 'action_view_pos',
            'show': len(all_purchase_orders) > 0,
            'sequence': 1,
        })
        invoice = []
        for po in all_purchase_orders:
            invoice += po.invoice_ids.ids
        buttons.append({
            'icon': 'dollar',
            'text': _lt('Vendor Bill'),
            'number': len(invoice),
            'action_type': 'object',
            'action': 'action_view_vendor_bill',
            'show': len(invoice) > 0,
            'sequence': 1,
        })
        return buttons

    def _get_stat_buttons(self):
        buttons = super(Project, self)._get_stat_buttons()
        all_sale_orders = self.env['sale.order'].search([('estimation_id', '=', self.estimation_id.id)])
        buttons.append({
            'icon': 'dollar',
            'text': _lt('Sale Orders'),
            'number': len(all_sale_orders),
            'action_type': 'object',
            'action': 'action_view_so',
            'show': len(all_sale_orders) > 0,
            'sequence': 1,
        })
        invoice = []
        for so in all_sale_orders:
            inv = so.invoice_ids.ids
            invoice += so.invoice_ids.ids
        buttons.append({
            'icon': 'dollar',
            'text': _lt('Invoices'),
            'number': len(invoice),
            'action_type': 'object',
            'action': 'action_view_invoice',
            'show': len(invoice) > 0,
            'sequence': 1,
        })
        return buttons

    def action_view_variation_invoice(self):
        self.ensure_one()
        all_sale_orders = self.env['sale.order'].search([('estimation_id', 'in', self.variation_ids.ids)])
        action_window = {
            "type": "ir.actions.act_window",
            "res_model": 'account.move',
            'name': _("%(name)s's Invoice", name=self.name),
            "context": {"create": False, "show_sale": True, 'default_move_type': 'out_invoice', },
        }
        invoice = []
        for so in all_sale_orders:
            inv = so.invoice_ids.ids
            invoice += so.invoice_ids.ids
        if len(invoice) == 1:
            action_window.update({
                "res_id": invoice[0],
                "views": [[False, "form"]],
            })
        else:
            action_window.update({
                "context": {'search_default_group_by_estimation': 1},
                "domain": [('id', 'in', invoice)],
                "views": [[False, "tree"], [False, "kanban"], [False, "pivot"],
                          [False, "graph"], [False, "activity"], [False, "form"]],
            })
        return action_window

    def action_view_invoice(self):
        self.ensure_one()
        all_sale_orders = self.env['sale.order'].search(
            [('estimation_id', '=', self.estimation_id.id), ('partner_id', '=', self.partner_id.id)])
        action_window = {
            "type": "ir.actions.act_window",
            "res_model": 'account.move',
            'name': _("%(name)s's Invoice", name=self.name),
            "context": {"create": False, "show_sale": True, 'default_move_type': 'out_invoice', },
        }
        invoice = []
        for so in all_sale_orders:
            inv = so.invoice_ids.ids
            invoice += so.invoice_ids.ids
        if len(invoice) == 1:
            action_window.update({
                "res_id": invoice[0],
                "views": [[False, "form"]],
            })
        else:
            action_window.update({
                "domain": [('id', 'in', invoice)],
                "views": [[False, "tree"], [False, "kanban"], [False, "pivot"],
                          [False, "graph"], [False, "activity"], [False, "form"]],
            })
        return action_window

    def action_view_inventory_adj(self):
        """ smart tab to show inventory adjustment """
        stock_quant = self.env['stock.quant'].search([('project_id', '=', self.id)])
        return {
            'type': 'ir.actions.act_window',
            'name': 'Inventory Adjustment',
            'view_mode': 'tree',
            'res_model': 'stock.quant',
            'context': "{'create':False}",
            'view_id': self.env.ref('stock.view_stock_quant_tree_inventory_editable').id,
            'domain': [('id', '=', stock_quant.id)]
        }

    def action_view_vendor_bill(self):
        self.ensure_one()
        all_purchase_orders = self.env['purchase.order'].search([('estimation_id', '=', self.estimation_id.id)])
        action_window = {
            "type": "ir.actions.act_window",
            "res_model": 'account.move',
            'name': _("%(name)s's Vendor Bill", name=self.name),
            "context": {"create": False, "show_sale": True},
        }
        invoice = []
        for po in all_purchase_orders:
            invoice += po.invoice_ids.ids
        if len(invoice) == 1:
            action_window.update({
                "res_id": invoice[0],
                "views": [[False, "form"]],
            })
        else:
            action_window.update({
                "domain": [('id', 'in', invoice)],
                "views": [[False, "tree"], [False, "kanban"], [False, "pivot"],
                          [False, "graph"], [False, "activity"], [False, "form"]],
            })
        return action_window

    def action_view_so(self):
        self.ensure_one()
        all_sale_orders = self.env['sale.order'].search(
            [('estimation_id', '=', self.estimation_id.id)])
        action_window = {
            "type": "ir.actions.act_window",
            "res_model": "sale.order",
            'name': _("%(name)s's Sale Order", name=self.name),
            'search_view_id': [self.env.ref('sale.sale_order_view_search_inherit_sale').id],
            "context": {"create": True, "show_sale": True},

        }

        if len(all_sale_orders) == 1:
            action_window.update({
                "res_id": all_sale_orders.id,
                "views": [[False, "form"]],
                "context": {"create": True, 'default_project_rel_id': self.id,
                            'default_estimation_id': self.estimation_id.id},
                # "views": [["form",False]],
            })

        else:
            action_window.update({
                "domain": [('id', 'in', all_sale_orders.ids)],
                "context": {'default_project_rel_id': self.id, 'default_estimation_id': self.estimation_id.id},
                "views": [[False, "tree"], [False, "kanban"], [False, "calendar"], [False, "pivot"],
                          [False, "graph"], [False, "activity"], [False, "form"]],

            })
        return action_window

    def action_view_pos(self):
        self.ensure_one()

        all_purchase_orders = self.env['purchase.order'].search(
            ['|', ('estimation_id', '=', self.estimation_id.id), ('estimation_id', 'in', self.variation_ids.ids),
             ]).filtered(lambda x: x.estimation_id)
        if not self.estimation_id and not self.variation_ids:
            all_purchase_orders = all_purchase_orders = self.env['purchase.order'].search(
                [('project_rel_id', '=', self.id), ('state', '!=', 'cancel')])
        action_window = {
            "type": "ir.actions.act_window",
            "res_model": "purchase.order",
            'name': _("%(name)s's Purchase Order", name=self.name),
            'search_view_id': [self.env.ref('purchase.purchase_order_view_search').id],
            "context": {"create": True, "show_sale": True, 'search_default_vendor': 1},

        }

        if len(all_purchase_orders) == 1:
            action_window.update({
                "res_id": all_purchase_orders.id,
                "views": [[False, "form"]],
                "context": {"create": True, 'default_project_rel_id': self.id,
                            'default_estimation_id': self.estimation_id.id},
                # "views": [["form",False]],
            })

        else:
            action_window.update({
                "domain": [('id', 'in', all_purchase_orders.ids)],
                "context": {'default_project_rel_id': self.id, 'default_estimation_id': self.estimation_id.id},
                "views": [[False, "tree"], [False, "kanban"], [False, "calendar"], [False, "pivot"],
                          [False, "graph"], [False, "activity"], [False, "form"]],

            })
        return action_window

    def action_view_purchase_milestone(self):
        return {
            'name': 'Purchase Milestone',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree',
            'res_model': 'purchase.milestone',
            'context': {'search_default_partner_new_id': 1},
            # 'search_default_partner_id': self.partner_id.id,
            'domain': [('project_id', '=', self.id)],
            'target': 'current'
        }

    def print_xlsx(self):
        """
        Wrapper used by the button/action. Creates workbook, calls generate_xlsx_report,
        closes workbook, saves result to self.fileout and returns download action.
        """
        # Only support single-record button (form button). If multiple, pick first.
        project = self
        file_io = io.BytesIO()
        workbook = xlsxwriter.Workbook(file_io, {'in_memory': True})

        # Keep data and objs signature compatible with older code
        data = {
            'ids': [project.id],
            'context': dict(self.env.context),
        }
        # generate_xlsx_report will iterate records in 'objs' (or self if objs None)
        self.generate_xlsx_report(workbook, data=data, objs=self)

        workbook.close()
        file_io.seek(0)
        file_bytes = file_io.getvalue()
        file_io.close()

        # encode and write into binary fields
        file_b64 = base64.b64encode(file_bytes)
        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'PROJECT_Report'
        filename = '%s_%s.xlsx' % (report_name, datetime_string)

        # write binary to current record (single record expected)
        self.write({
            'fileout': file_b64,
            'fileout_filename': filename
        })

        # return action to download
        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': '/web/content/?model=%s&id=%s&field=fileout&filename=%s&download=true' % (
                self._name, self.id, filename),
        }

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        if objs is None:
            projects = self
        else:
            if hasattr(objs, 'mapped'):
                projects = objs
            else:
                ids = data.get('ids') if data and data.get('ids') else []
                projects = self.env['project.project'].browse(ids) if ids else self

        sheet = workbook.add_worksheet('PROJECT REPORT')

        # === Formats ===
        fmt_title = workbook.add_format({
            'font_size': 16, 'bold': True, 'align': 'center', 'valign': 'vcenter'
        })
        fmt_subhead = workbook.add_format({'font_size': 12, 'bold': True, 'bg_color': '#D3D3D3'})
        fmt_bold = workbook.add_format({'bold': True, 'font_size': 10})
        fmt_bold_head = workbook.add_format({'bold': True, 'font_size': 10, 'bg_color': '#D3D3D3'})
        fmt_normal = workbook.add_format({'font_size': 10})
        fmt_currency = workbook.add_format({'num_format': '#,##0.00', 'font_size': 10})
        fmt_date = workbook.add_format({'num_format': 'dd-mm-yyyy', 'font_size': 10})
        fmt_border = workbook.add_format({'border': 1, 'font_size': 10, 'valign': 'vcenter'})
        fmt_border_bold = workbook.add_format({
            'border': 1, 'bold': True, 'align': 'center',
            'valign': 'vcenter', 'bg_color': '#D9E1F2'
        })
        fmt_outer_border = workbook.add_format({'border': 7, 'valign': 'top'})  # outer box

        row = 0

        for project in projects:
            sheet.set_column(0, 6, 20)

            section_start_row = row
            section_start_col = 0

            # === Reserve space for header (logo + title) ===
            logo_row = section_start_row
            title_row = section_start_row + 1
            row = title_row + 2

            # === Insert logo ===
            skip_logo_cells = set()
            if project.company_id.logo:
                image_data = io.BytesIO(base64.b64decode(project.company_id.logo))
                logo_row, logo_col = title_row, 4  # Adjust position
                logo_height_cells = 4  # Approx number of rows logo covers
                logo_width_cells = 1  # Number of columns logo covers

                # Insert logo image
                sheet.insert_image(logo_row, logo_col, "logo.png", {
                    'image_data': image_data,
                    'x_offset': 5,
                    'y_offset': 5,
                    'x_scale': 0.08,
                    'y_scale': 0.05,
                    'positioning': 1  # Anchored inside cell
                })

                # Collect logo-covered cells
                skip_logo_cells = {
                    (r, c)
                    for r in range(logo_row, logo_row + logo_height_cells)
                    for c in range(logo_col, logo_col + logo_width_cells)
                }

                # === Make logo background pure white (no border, no color) ===
                fmt_white_bg = workbook.add_format({'bg_color': '#FFFFFF', 'border': 0})
                for r in range(logo_row, logo_row + logo_height_cells):
                    for c in range(logo_col, logo_col + logo_width_cells):
                        sheet.write_blank(r, c, None, fmt_white_bg)

            # === Title ===
            sheet.merge_range(title_row, 0, title_row + 4, 4, 'PROJECT REPORT', fmt_title)
            row = title_row + 6

            # === Company & Date ===
            sheet.write(row, 0, 'Company:', fmt_bold)
            sheet.write(row, 1, project.company_id.name or self.env.user.company_id.name, fmt_normal)
            sheet.write(row, 3, 'Report Date:', fmt_bold)
            sheet.write(row, 4, datetime.now().strftime('%d-%m-%Y'), fmt_normal)
            row += 2

            # === Project Summary ===
            sheet.write(row, 0, 'Project Summary', fmt_subhead)
            row += 2

            sheet.write(row, 0, 'Project Name', fmt_bold)
            sheet.write(row, 1, project.name or '', fmt_normal)
            row += 1

            sheet.write(row, 0, 'Client', fmt_bold)
            sheet.write(row, 1, project.partner_id.name or '', fmt_normal)
            row += 1

            sheet.write(row, 0, 'Project Manager', fmt_bold)
            sheet.write(row, 1, project.user_id.name or '', fmt_normal)
            row += 1

            sheet.write(row, 0, 'Start Date', fmt_bold)
            if project.date_start:
                sheet.write_datetime(row, 1, project.date_start, fmt_date)
            else:
                sheet.write(row, 1, '')
            row += 1

            sheet.write(row, 0, 'Completion Date', fmt_bold)
            if project.date:
                sheet.write_datetime(row, 1, project.date, fmt_date)
            else:
                sheet.write(row, 1, '')
            row += 3

            # === Financial Summary ===
            sheet.write(row, 0, 'Financial Summary', fmt_subhead)
            sheet.merge_range(row, 3, row, 4, 'Financial Summary (Variation)', fmt_subhead)
            row += 2

            # --- Calculations ---
            total_project_value = sum(project.category_line_ids.mapped('sub_total')) or 0.0
            invoice_amount = sum(
                invoice.amount_total
                for invoice in project.estimation_id.sale_id.invoice_ids
                if invoice.state in ['posted', 'open']
            )
            remaining_amount_to_invoice = total_project_value - invoice_amount

            # total_payment_received = sum(
            #     invoice.amount_total
            #     for invoice in project.estimation_id.sale_id.invoice_ids
            #     if invoice.payment_state in ['paid', 'in_payment']
            # )
            total_payment_received = sum(
                invoice.amount_total - invoice.amount_residual
                for invoice in project.estimation_id.sale_id.invoice_ids
            )
            print("total_payment_received", total_payment_received)

            total_variation_value = sum(project.variation_category_line_ids.mapped('sub_total')) or 0.0
            variation_invoice_amount = sum(
                invoice.amount_total
                for so in project.variation_ids.sale_id
                for invoice in so.invoice_ids
                if invoice.state in ['posted', 'open']
            )
            variation_balance_amount = total_variation_value - variation_invoice_amount
            # variation_payment_amount = sum(
            #     invoice.amount_total
            #     for so in project.variation_ids.sale_id
            #     for invoice in so.invoice_ids
            #     if invoice.payment_state in ['paid', 'in_payment']
            # )
            variation_payment_amount = sum(
                invoice.amount_total - invoice.amount_residual
                for so in project.variation_ids.sale_id
                for invoice in so.invoice_ids
            )

            # --- Main Financial Values ---
            sheet.write(row, 0, 'Total Project Value', fmt_bold)
            sheet.write_number(row, 1, total_project_value, fmt_currency)
            row += 1

            sheet.write(row, 0, 'Invoice Amount', fmt_bold)
            sheet.write_number(row, 1, invoice_amount, fmt_currency)
            row += 1

            sheet.write(row, 0, 'Remaining Amount to Invoice', fmt_bold)
            sheet.write_number(row, 1, remaining_amount_to_invoice, fmt_currency)
            row += 1

            sheet.write(row, 0, 'Total Payment Received', fmt_bold)
            sheet.write_number(row, 1, total_payment_received, fmt_currency)
            row += 1

            # Variation
            base_row = row - 4
            sheet.write(base_row, 3, 'Total Estimation Value', fmt_bold)
            sheet.write_number(base_row, 4, total_variation_value, fmt_currency)
            sheet.write(base_row + 1, 3, 'Invoice Amount', fmt_bold)
            sheet.write_number(base_row + 1, 4, variation_invoice_amount, fmt_currency)
            sheet.write(base_row + 2, 3, 'Balance Amount', fmt_bold)
            sheet.write_number(base_row + 2, 4, variation_balance_amount, fmt_currency)
            sheet.write(base_row + 3, 3, 'Total Payment Received', fmt_bold)
            sheet.write_number(base_row + 3, 4, variation_payment_amount, fmt_currency)

            row += 2

            # === Vendor Payments ===
            sheet.write(row, 0, 'Vendor Payments', fmt_subhead)
            row += 2

            total_vendor_payments = sum(po.amount_total for po in project.purchase_details_ids if po.state == 'done')
            other_debt = project.total_expense or 0.0

            sheet.write(row, 0, 'Total Vendor Payments', fmt_bold)
            sheet.write_number(row, 1, total_vendor_payments, fmt_currency)
            row += 2

            # --- Other Debt (Mobilizations) ---
            sheet.write(row, 0, 'Other Debt', fmt_subhead)
            row += 1

            sheet.write(row, 0, 'Description', fmt_border_bold)
            sheet.write(row, 1, 'Amount', fmt_border_bold)
            row += 1

            for mob in project.mobilization_ids:
                sheet.write(row, 0, mob.name or '', fmt_border)
                sheet.write_number(row, 1, mob.amount, fmt_border)
                row += 1
            row += 1

            # total_other_debt = sum(mob.amount for mob in project.mobilization_ids)
            # sheet.write_number(row, 1, total_other_debt, fmt_border_bold)
            # row += 3

            # === Profit Calculation ===
            sheet.write(row, 0, 'Profit Calculation', fmt_subhead)
            row += 2

            total_value = total_project_value + total_variation_value
            total_cost = total_vendor_payments + (other_debt or 0.0)
            gross_profit = total_value - total_cost
            labour_cost = project.labour_cost
            net_profit = gross_profit - labour_cost

            sheet.write(row, 0, 'Total Project Value', fmt_bold)
            sheet.write_number(row, 1, total_value, fmt_currency)
            row += 1

            sheet.write(row, 0, 'Total Vendor Payments', fmt_bold)
            sheet.write_number(row, 1, total_vendor_payments, fmt_currency)
            row += 1

            sheet.write(row, 0, 'Other Direct Costs', fmt_bold)
            sheet.write_number(row, 1, other_debt or 0.0, fmt_currency)
            row += 1

            sheet.write(row, 0, 'Total Expense', fmt_bold)
            sheet.write_number(row, 1, total_cost, fmt_currency)
            row += 1

            sheet.write(row, 0, 'Gross Profit', fmt_bold_head)
            sheet.write_number(row, 1, gross_profit, fmt_currency)
            row += 1

            sheet.write(row, 0, 'Labour Cost', fmt_bold)
            sheet.write_number(row, 1, labour_cost, fmt_currency)
            row += 1

            sheet.write(row, 0, 'Net Profit', fmt_bold_head, )
            sheet.write_number(row, 1, net_profit, fmt_currency)
            row += 3

            # === Draw border (excluding logo area) ===
            section_end_row = row
            section_end_col = 4  # Adjust as needed

            for r in range(section_start_row, section_end_row + 1):
                for c in range(section_start_col, section_end_col + 1):
                    if (r, c) not in skip_logo_cells:
                        sheet.conditional_format(r, c, r, c, {
                            'type': 'no_blanks',
                            'format': fmt_outer_border
                        })
                        sheet.conditional_format(r, c, r, c, {
                            'type': 'blanks',
                            'format': fmt_outer_border
                        })

            row += 2

    # def print_xlsx(self):
    #     active_ids_tmp = self.env.context.get('active_ids')
    #     active_model = self.env.context.get('active_model')
    #     data = {
    #         # 'output_type': self.read()[0]['output_type'][0],
    #         'ids': active_ids_tmp,
    #         'context': {'active_model': active_model},
    #     }
    #     file_io = BytesIO()
    #     workbook = xlsxwriter.Workbook(file_io)
    #
    #     self.generate_xlsx_report(workbook, data=data)
    #
    #     workbook.close()
    #     fout = encodebytes(file_io.getvalue())
    #
    #     datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
    #     report_name = 'PROJECT Report'
    #     filename = '%s_%s' % (report_name, datetime_string)
    #     self.write({'fileout': fout, 'fileout_filename': filename})
    #     file_io.close()
    #     filename += '%2Exlsx'
    #
    #     return {
    #         'type': 'ir.actions.act_url',
    #         'target': 'new',
    #         'url': 'web/content/?model=' + self._name + '&id=' + str(
    #             self.id) + '&field=fileout&download=true&filename=' + filename,
    #     }

    # def generate_xlsx_report(self, workbook, data=None, objs=None):
    #     sheet = workbook.add_worksheet('PROJECT STATUS')
    #     format0 = workbook.add_format({'font_size': 12, 'align': 'left'})
    #     formatr = workbook.add_format({'font_size': 12, 'align': 'right'})
    #     format1 = workbook.add_format({'font_size': 12, 'align': 'left', 'bold': True})
    #     formath = workbook.add_format({'font_size': 12, 'align': 'left', 'bold': True, 'color': "Red"})
    #     date_style = workbook.add_format(
    #         {'text_wrap': True, 'num_format': 'dd-mm-yyyy', 'font_size': 12, 'align': 'left'})
    #     border_text_centr = workbook.add_format(
    #         {'border': 1, 'align': 'center', 'font_size': 14, 'bold': True})
    #     text_border_right = workbook.add_format({'right': 1})
    #     text_border_bottom = workbook.add_format({'bottom': 1})
    #     text_border_bottom_right = workbook.add_format({'bottom': 1, 'right': 1})
    #     row = 0
    #     v_sum = 0.00
    #     if self.env.user.company_id.logo:
    #         company_logo = io.BytesIO(base64.b64decode(self.env.user.company_id.logo))
    #         sheet.insert_image(2, 5, "image.png", {'image_data': company_logo, "x_scale": 0.2, "y_scale": 0.2})
    #
    #     sheet.merge_range(row, 0, row, 6, 'PROJECT STATUS', border_text_centr)
    #     row += 2
    #     sheet.set_column(0, 0, 20)
    #     sheet.write(row, 0, "Company: ", format1)
    #     sheet.write(row, 1, self.env.user.company_id.name, format0)
    #     row += 1
    #     sheet.write(row, 0, "Project: ", format1)
    #     sheet.write(row, 1, self.name, format0)
    #     row += 1
    #     sheet.write(row, 0, "Estimation: ", format1)
    #     sheet.write(row, 1, self.estimation_id.name, format0)
    #     row += 1
    #     sheet.write(row, 0, "Start Date: ", format1)
    #     sheet.write(row, 1, self.date_start if self.date_start else "", date_style)
    #     row += 1
    #     sheet.write(row, 0, "End Date:", format1)
    #     sheet.write(row, 1, self.date if self.date else "", date_style)
    #
    #     row += 2
    #     sheet.write(row, 0, "PURCHASE & EXPENSE", formath)
    #     row += 1
    #     sheet.write(row, 0, "Total Expense", format0)
    #     sheet.write(row, 3, format(self.total_expense, ".2f"), formatr)
    #     row += 1
    #     sheet.write(row, 0, "Open Liability", format0)
    #     sheet.write(row, 3, format(self.open_liability, ".2f"), formatr)
    #     row += 1
    #     sheet.write(row, 0, "Total Expense + Open Liability", format0)
    #     sheet.write(row, 3, format(self.total_expense_open_liability, ".2f"), formatr)
    #     row += 1
    #     sheet.write(row, 0, "Amount Paid(Import)", format0)
    #     sheet.write(row, 3, format(self.amount_paid, ".2f"), formatr)
    #     row += 1
    #     sheet.write(row, 0, "Total Paid", format0)
    #     sheet.write(row, 3, format(self.total_paid, ".2f"), formatr)
    #
    #     row += 2
    #     sheet.write(row, 0, "SALES", formath)
    #     row += 1
    #     sheet.write(row, 0, "Project Value", format0)
    #     sheet.write(row, 3, format(self.project_value, ".2f"), formatr)
    #     row += 1
    #     sheet.write(row, 0, "Total Project Value import", format0)
    #     sheet.write(row, 3, format(self.total_project_value_import, ".2f"), formatr)
    #     row += 1
    #     sheet.write(row, 0, "Total Invoice Value", format0)
    #     sheet.write(row, 3, format(self.total_project_value, ".2f"), formatr)
    #     row += 1
    #     sheet.write(row, 0, "Total Variation Value", format0)
    #     sheet.write(row, 3, format(self.total_variation_value, ".2f"), formatr)
    #     row += 1
    #     sheet.write(row, 0, "Outstanding Amount", format0)
    #     sheet.write(row, 3, format(self.outstanding_amount, ".2f"), formatr)
    #     row += 1
    #     sheet.write(row, 0, "Total Amount Received", format0)
    #     sheet.write(row, 3, format(self.total_amount_received, ".2f"), formatr)
    #
    #     # sheet.merge_range(0, 6, 22, 6, "", text_border_right)
    #     # sheet.merge_range(22, 0, 22, 5, "", text_border_bottom)
    #     # sheet.write(22, 6, "", text_border_bottom_right)
    #
    #     sheet.write(0, 6, "", text_border_right)
    #     sheet.write(1, 6, "", text_border_right)
    #     sheet.write(2, 6, "", text_border_right)
    #     sheet.write(3, 6, "", text_border_right)
    #     sheet.write(4, 6, "", text_border_right)
    #     sheet.write(5, 6, "", text_border_right)
    #     sheet.write(6, 6, "", text_border_right)
    #     sheet.write(7, 6, "", text_border_right)
    #     sheet.write(8, 6, "", text_border_right)
    #     sheet.write(9, 6, "", text_border_right)
    #     sheet.write(10, 6, "", text_border_right)
    #     sheet.write(11, 6, "", text_border_right)
    #     sheet.write(12, 6, "", text_border_right)
    #     sheet.write(13, 6, "", text_border_right)
    #     sheet.write(14, 6, "", text_border_right)
    #     sheet.write(15, 6, "", text_border_right)
    #     sheet.write(16, 6, "", text_border_right)
    #     sheet.write(17, 6, "", text_border_right)
    #     sheet.write(18, 6, "", text_border_right)
    #     sheet.write(19, 6, "", text_border_right)
    #     sheet.write(20, 6, "", text_border_right)
    #     sheet.write(21, 6, "", text_border_right)
    #     sheet.write(22, 0, "", text_border_bottom)
    #     sheet.write(22, 1, "", text_border_bottom)
    #     sheet.write(22, 2, "", text_border_bottom)
    #     sheet.write(22, 3, "", text_border_bottom)
    #     sheet.write(22, 4, "", text_border_bottom)
    #     sheet.write(22, 5, "", text_border_bottom)
    #     sheet.write(22, 6, "", text_border_bottom_right)

    # TO DO : Print project registration excel, which is defined in sales order.
    def print_project_reg_xlsx(self):
        if self.sale_order_id:
            pass
            # so_id = self.sale_order_id.id
            # model = 'sale.order'
            # data = {
            #     'ids': [so_id],
            #     'context': {'active_model': model},
            # }
            # self.sale_order_id.print_xlsx(data)

    def generate_xlsx_report_pro_reg(self, workbook, data=None, objs=None):
        """ xlsx report to get the report """
        sheet = workbook.add_worksheet('PROJECT REGISTRATION FORM')
        # format0 = workbook.add_format({'font_size': 20, 'align': 'center', 'bold': True, 'border': 1})
        format1 = workbook.add_format({'font_size': 10, 'align': 'vcenter', 'border': 1, })
        format2 = workbook.add_format({'font_size': 10, 'align': 'vcenter', 'bold': True, 'border': 1})
        # format11 = workbook.add_format({'font_size': 12, 'align': 'center', 'bold': True})
        # date_style = workbook.add_format({'text_wrap': True, 'num_format': 'dd-mm-yyyy', 'border': 1})
        # border_text_centr = workbook.add_format(
        #     {'border': 1, 'align': 'center', 'font_size': 14, 'bold': True})
        format0 = workbook.add_format({'font_size': 12, 'align': 'left'})
        formatr = workbook.add_format({'font_size': 10, 'align': 'right'})
        format12 = workbook.add_format({'font_size': 12, 'align': 'left', 'bold': True})
        date_style = workbook.add_format(
            {'text_wrap': True, 'num_format': 'dd-mm-yyyy', 'font_size': 12, 'align': 'left'})
        border_text_centr = workbook.add_format(
            {'border': 1, 'align': 'center', 'font_size': 14, 'bold': True})

        if self.env.user.company_id.logo:
            company_logo = io.BytesIO(base64.b64decode(self.env.user.company_id.logo))
            sheet.insert_image(2, 8, "image.png", {'image_data': company_logo, "x_scale": 0.2, "y_scale": 0.2})
        row = 0
        v_sum = 0.00
        sheet.merge_range(row, 0, row, 8, 'PROJECT REGISTRATION FORM', border_text_centr)
        # sheet.insert_image(row, 7, "image.png", {'image_data': company_logo})
        row += 1
        sheet.set_column(0, 0, 20)
        sheet.write(row, 0, "Company: ", format12)
        sheet.write(row, 1, self.env.user.company_id.name, format0)
        row += 1
        sheet.write(row, 0, "Project: ", format12)
        sheet.write(row, 1, self.name, format0)
        row += 1
        sheet.write(row, 0, "Estimation: ", format12)
        sheet.write(row, 1, self.estimation_id.name, format0)
        row += 1
        sheet.write(row, 0, "Start Date: ", format12)
        sheet.write(row, 1, self.date_start if self.date_start else "", date_style)
        row += 1
        sheet.write(row, 0, "End Date:", format12)
        sheet.write(row, 1, self.date if self.date else "", date_style)
        row += 2
        sheet.set_column(0, 8, 15)
        # sheet.set_column(6, 7, 15)
        sheet.merge_range(row, 0, row, 4, self.partner_id.contact_address, format2)
        sheet.merge_range(row, 5, row, 8, '', format1)

        row += 1
        sheet.merge_range(row, 0, row, 4, 'Contact Person :' + self.partner_id.name, format2)
        sheet.merge_range(row, 5, row, 8, 'Email/Telephone :' + str(self.partner_id.email), format2)

        row += 1
        sheet.merge_range(row, 0, row, 2, '', format1)
        sheet.merge_range(row, 3, row, 4, 'DIrham', format1)
        sheet.merge_range(row, 5, row, 6, 'Commencement Date', format1)
        sheet.merge_range(row, 7, row, 8, self.sale_order_id.date_order, date_style)

        row += 1
        sheet.merge_range(row, 0, row, 2, '', format1)
        sheet.merge_range(row, 3, row, 4, '', format1)
        sheet.merge_range(row, 5, row + 1, 6, 'Completion Date', format1)
        sheet.merge_range(row, 7, row + 1, 8, self.date or '', date_style)

        row += 1
        sheet.merge_range(row, 0, row, 2, '', format1)
        sheet.merge_range(row, 3, row, 4, '', format1)

        row += 1
        sheet.merge_range(row, 0, row + 1, 2, 'Total Project Value', format2)
        sheet.merge_range(row, 3, row + 1, 4, format(self.project_value, ".2f"), formatr)
        sheet.merge_range(row, 5, row, 8, 'INVOICING & PAYMENT SCHEDULE', format2)
        row += 1
        sheet.write(row, 5, 'Payment Type', format1)
        sheet.write(row, 6, 'Invoice Date', format1)
        sheet.write(row, 7, 'Amount-Dh', format1)
        sheet.write(row, 8, 'Due On', format1)

        row += 1
        sheet.merge_range(row, 0, row, 2, 'Project Manager', format2)
        sheet.merge_range(row, 3, row, 4, 'KP/MM', format2)
        row += 1
        sheet.merge_range(row, 0, row, 2, 'Remarks', format1)
        sheet.merge_range(row, 3, row, 4, '', format1)
        for i in self.sale_order_id.milestone_line_ids:
            perc = i.percentage * 100
            sheet.write(row, 5, str(perc) + '%' + ' ' + str(i.milestone), format1)
            sheet.write(row, 7, str(i.sale_line_id.price_subtotal), format1)
            v_sum += i.sale_line_id.price_subtotal
            row += 1
        row += 1
        sheet.merge_range(row, 0, row, 2, 'Sales', format1)
        sheet.merge_range(row, 3, row, 4, str(self.sale_order_id.user_id.name), format1)
        sheet.merge_range(row, 5, row, 6, '5% VAT', format1)
        vat = (v_sum * 5) / 100
        sheet.merge_range(row, 5, row, 6, str(vat), format1)

        row += 1
        sheet.merge_range(row, 0, row, 2, '', format1)
        sheet.merge_range(row, 3, row, 4, '', format1)
        sheet.merge_range(row, 5, row, 6, 'TOTAL', format2)
        sheet.merge_range(row, 7, row, 8, str(v_sum), format2)

        row += 1
        sheet.merge_range(row, 0, row, 4, 'Remarks', format1)
        sheet.merge_range(row, 5, row, 8, 'Purchase Order Ref', format1)

        row += 1
        sheet.merge_range(row, 0, row, 4, str(self.sale_order_id.client_order_ref), format1)
        sheet.merge_range(row, 0, row, 4, '', format1)

        row += 1
        sheet.merge_range(row, 0, row, 2, 'G.M', format1)
        sheet.merge_range(row, 3, row, 4, 'Finance & HR Admin', format1)
        sheet.write(row, 5, 'Project Engineer : ', format1)
        sheet.write(row, 6, 'Q.S', format1)
        sheet.write(row, 7, 'Architect:', format1)
        sheet.write(row, 7, 'Accountant:', format1)

        row += 1
        sheet.merge_range(row, 0, row, 2, '', format1)
        sheet.merge_range(row, 2, row, 4, 'SS', format1)
        sheet.write(row, 5, 'KP/MM', format1)
        sheet.write(row, 6, 'MT', format1)
        sheet.write(row, 7, 'MA', format1)
        sheet.write(row, 7, 'JJG', format1)

        row += 1
        # sheet.merge_range(row, 0, row, 4,
        #                   'Project NO:' + str(self.name) or '' + '\n' + 'Date:' + str(date.today()),
        #                   format2)
        # sheet.merge_range(row, 5, row, 8, 'Approved By  ' + '\n' + 'JC',
        #                   format2)

    def print_project_reg_xlsx(self, data=False):
        """ adding a button in project form to get the report """
        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        if not data:
            data = {
                # 'output_type': self.read()[0]['output_type'][0],
                'ids': active_ids_tmp,
                'context': {'active_model': active_model},
            }
        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)

        self.generate_xlsx_report_pro_reg(workbook, data=data)

        workbook.close()
        fout = encodebytes(file_io.getvalue())

        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'PROJECT REGISTRATION FORM'
        filename = '%s_%s' % (report_name, datetime_string)
        self.write({'fileout': fout, 'fileout_filename': filename})
        file_io.close()
        filename += '%2Exlsx'

        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': 'web/content/?model=' + self._name + '&id=' + str(
                self.id) + '&field=fileout&download=true&filename=' + filename,
        }

    def name_get(self):
        result = []
        for rec in self:
            name = rec.name + '[' + str(rec.estimation_id.name) + '] '
            result.append((rec.id, name))
        return result

    def get_task(self):
        """ adding details in smart tab """
        # all_sale_orders = self.env['sale.order'].search([('estimation_id', '=', self.estimation_id.id)])
        data = self.env['project.task'].search(
            [('project_id', '=', self.id),
             ('parent_id', '=', False)])
        # self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Tasks',
            'view_mode': 'tree,form',
            'res_model': 'project.task',
            'context': {'search_default_group_by_project_id': 1},
            'domain': [('id', 'in', data.ids)],
        }

    def compute_task_count(self):
        for rec in self:
            rec.project_task_count = self.env['project.task'].search_count(
                [('project_id', '=', self.id),
                 ('parent_id', '=', False)])


class MobilizationExpense(models.Model):
    _name = 'mobilization.expense.line'
    _description = "Mobilization Expense"

    name = fields.Char(string="Description")
    amount = fields.Float(string="Amount")
    parent_id = fields.Many2one('project.project', "Project Id")
