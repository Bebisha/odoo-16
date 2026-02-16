# -*- coding: utf-8 -*-
from datetime import date

from odoo import fields, models, api, _
from odoo.exceptions import UserError


class AssetTransfer(models.Model):
    _name = "asset.transfer"
    _description = 'Asset Transfer'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char(string='Name', help='Give a name to the Transfer',
                       copy=False, default=lambda self: _('New'), readonly=True)
    asset_id = fields.Many2one('account.asset', string='Asset', required=True)
    transfer_asset_id = fields.Many2one('account.asset')
    date = fields.Date(string='Date', default=fields.Date.today(), help="Date")
    company_branch_id = fields.Many2one('res.company', string='Transfer Company',
                                        help="Transferring Company",
                                        copy=False, required=True)
    responsible = fields.Many2one('hr.employee', string='Responsible',
                                  default=lambda self: self.env.user.id,
                                  readonly=False,
                                  help="Responsible person for the transfer")
    state = fields.Selection(
        [('draft', 'Draft'), ('cancel', 'Cancelled'), ('transfer', 'Transferred'),
         ('done', 'Done')],
        string='Status', readonly=True, copy=False, default='draft',
        help=" * The 'Draft' status is used when a transfer is created and unconfirmed Transfer.\n"
             " * The 'Transferred' status is used when the user confirm the transfer. It stays in the open status till the other branch/company receive the employee.\n"
             " * The 'Done' status is set automatically when the employee is Joined/Received.\n"
             " * The 'Cancelled' status is used when user cancel Transfer.")
    company_id = fields.Many2one('res.company', string='Company',
                                 related='asset_id.company_id',
                                 help="Company")
    transferred = fields.Boolean(string='Transferred', copy=False,
                                 default=False, compute='_compute_transferred',
                                 help="Transferred")
    note = fields.Text(string='Internal Notes',
                       help="Specify notes for the transfer if any")
    account_depreciation_id = fields.Many2one('account.account',
                                              domain="[('deprecated', '=', False)]",
                                              string="Depreciation Account")
    account_depreciation_expense_id = fields.Many2one('account.account',
                                                      domain="[('deprecated', '=', False)]",
                                                      string="Expense Account")
    # gain_loss_account = fields.Many2one('account.account',
    #                                     domain="[('deprecated', '=', False)]",
    #                                     string="Gain or loss Account")

    journal_id = fields.Many2one('account.journal',
                                 string='Journal',
                                 domain="[('type', '=', 'general')]",
                                 store=True, readonly=False
                                 )
    picking_ids = fields.One2many('stock.picking', 'asset_transfer_id', string='Transfer')
    transfer_count = fields.Integer(compute='compute_count')
    s_picking_type_id = fields.Many2one('stock.picking.type', string="Source Company Picking Type", required=True,
                                        help="Picking Type should be Delivery order.")
    d_picking_type_id = fields.Many2one('stock.picking.type', string="Dest. Company Picking Type", required=True,
                                        help="Picking Type should be Receipts.")
    s_picking_id = fields.Many2one('stock.picking', 'Source Company Picking Out', readonly=1)
    d_picking_id = fields.Many2one('stock.picking', 'Destination Company Picking In', readonly=1)

    @api.onchange('company_id')
    def onchange_scompany(self):
        if self.company_id:
            self.s_picking_type_id = self.env['stock.picking.type'].search(
                [('warehouse_id.company_id', '=', self.company_id.id), ('code', '=', 'outgoing')], limit=1).id

    @api.onchange('company_branch_id')
    def onchange_company(self):
        if self.company_branch_id:
            self.d_picking_type_id = self.env['stock.picking.type'].sudo().search(
                [('warehouse_id.company_id', '=', self.company_branch_id.id), ('code', '=', 'incoming')], limit=1).id

    @api.onchange('company_branch_id')
    def onchange_account(self):
        if self.company_branch_id:
            domain = {
                'domain': {
                    'account_depreciation_id': [
                        ('company_id', '=', self.company_branch_id.id)
                    ],
                    'account_depreciation_expense_id': [
                        ('company_id', '=', self.company_branch_id.id)
                    ],
                    'journal_id': [
                        ('company_id', '=', self.company_branch_id.id)
                    ]
                }
            }
            return domain

    def create_asset(self):
        """ function for transfer asset"""
        self.transfer_asset_id = self.asset_id
        depreciation_value = 0
        accumulated_depreciation = 0
        original_value = 0

        asset = self.asset_id.sudo().read(
            ['depreciation_entries_count', 'gross_increase_count', 'total_depreciation_entries_count', 'name',
             'asset_type', 'method', 'method_number', 'method_period', 'method_progress_factor',
             'prorata_computation_type', 'prorata_date', 'paused_prorata_date',
             'original_value', 'book_value', 'value_residual', 'salvage_value', 'total_depreciable_value',
             'gross_increase_value',
             'non_deductible_tax_value', 'acquisition_date', 'disposal_date', 'already_depreciated_amount_import',
             'asset_lifetime_days', 'asset_paused_days'])[0]
        del asset['id']

        asset.update({
            'company_id': self.company_branch_id.id,
            'currency_id': self.company_branch_id.currency_id.id,
            'original_value': original_value,
            'account_asset_id': self.account_depreciation_id.id,
            'account_depreciation_id': self.account_depreciation_id.id,
            'account_depreciation_expense_id': self.account_depreciation_expense_id.id,
            'journal_id': self.journal_id.id
        })
        self.asset_id = self.env['account.asset'].sudo().create(asset)

    def create_picking(self):
        for rec in self:
            out_pick = self.env['stock.picking.type'].sudo().search(
                [('code', '=', 'outgoing'), ('company_id', '=', self.transfer_asset_id.company_id.sudo().id)], limit=1)
            in_pick = self.env['stock.picking.type'].sudo().search(
                [('code', '=', 'incoming'), ('company_id', '=', self.asset_id.company_id.sudo().id)], limit=1)

            out_picking = self.env['stock.picking'].sudo().create({
                'location_id': out_pick.sudo().default_location_src_id.id,
                'location_dest_id': out_pick.sudo().default_location_dest_id.id,
                'picking_type_id': out_pick.sudo().id,
                'origin': rec.name,
                'immediate_transfer': False,
                'company_id': out_pick.company_id.id,

            })
            move = self.env['stock.move'].sudo().create({
                'name': rec.transfer_asset_id.related_product_id.name,
                'product_id': rec.transfer_asset_id.related_product_id.id,
                'product_uom_qty': 1,
                'picking_id': out_picking.id,
                'picking_type_id': out_pick.sudo().id,
                'location_id': out_pick.sudo().default_location_src_id.id,
                'location_dest_id': out_pick.sudo().default_location_dest_id.id,
            })
            out_picking.action_confirm()

            rec.write({
                'picking_ids': [(4, out_picking.id)],
            })
            out_picking.post_message(picking_type_id=out_picking.picking_type_id.code,
                                     company_id=self.asset_id.company_id.name,
                                     asset=self.name)
            in_picking = self.env['stock.picking'].sudo().create({
                'location_id': in_pick.sudo().default_location_src_id.id,
                'location_dest_id': in_pick.sudo().default_location_dest_id.id,
                'picking_type_id': in_pick.sudo().id,
                'origin': rec.name,
                'immediate_transfer': False,
                'company_id': in_pick.company_id.id,
            })
            in_picking.action_confirm()
            rec.write({
                'picking_ids': [(4, in_picking.id)],
            })

    def action_transfer(self):
        """ Button action for transfering the employee """
        if not self.company_branch_id:
            raise UserError(_(
                'You should select the branch/company.'))
        if self.company_branch_id == self.company_id:
            raise UserError(_(
                'You cannot transfer to the same company.'))
        self.create_asset()
        self.write({
            's_picking_id': self.create_picking(source=True),
            'd_picking_id': self.create_picking(source=False),
            'state': 'transfer'
        })

    def create_picking(self, source):
        if source:
            context = {"default_picking_type_id": self.s_picking_type_id.id}
            picking_type_id = self.s_picking_type_id

            partner_id = self.asset_id.company_id.partner_id
            company_id = self.transfer_asset_id.company_id
        else:
            context = {"default_picking_type_id": self.d_picking_type_id.id}
            picking_type_id = self.d_picking_type_id
            partner_id = self.transfer_asset_id.company_id.partner_id
            company_id = self.asset_id.company_id
        picking = (
            self.env["stock.picking"]
            .with_context(context)
            .sudo()
            .create({"company_id": company_id.id, "picking_type_id": picking_type_id.id,
                     "partner_id": partner_id.id, 'origin': self.name})
        )

        values = {
            "company_id": company_id.id,
            "product_id": self.transfer_asset_id.related_product_id.id,
            "product_uom_qty": 1,
            "name": self.transfer_asset_id.related_product_id.name,
            "picking_id": picking.id,
            "location_id": picking.location_id.id,
            "location_dest_id": picking.location_dest_id.id,
        }
        move = self.env["stock.move"].sudo().create(values)
        picking.post_message(picking_type_id=picking_type_id.code,
                             from_company_id=self.transfer_asset_id.company_id.name,
                             to_company_id=self.asset_id.company_id.name,
                             asset=self.name)
        self.write({
            'picking_ids': [(4, picking.id)],
        })

    def action_view_transfer(self):
        """ Redirect action for show Transfer"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Asset Transfer',
            'view_mode': 'tree,form',
            'res_model': 'stock.picking',
            'domain': [('id', 'in', self.picking_ids.ids)],
            # 'res_id': self.picking_id.id,

        }

    def compute_count(self):
        for record in self:
            record.transfer_count = self.env['stock.picking'].search_count(
                [('id', 'in', self.picking_ids.ids)])

    #
    def _compute_transferred(self):
        """ function for calculating transfered """
        for rec in self:
            rec.transferred = True if \
                rec.company_branch_id in rec.env.user.company_ids else False

    @api.model_create_multi
    def create(self, vals_list):
        # for vals in vals_list:
        #     vals['name'] = "Transfer: " + self.env['account.asset'].browse(
        #         vals['asset_id']).name
        # return super(AssetTransfer, self).create(vals_list)
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('asset.transfer.sequence')
        return super(AssetTransfer, self).create(vals_list)

    def cancel_transfer(self):
        """ functionality of canceling transfer request"""
        for rec in self:
            rec.state = 'cancel'
