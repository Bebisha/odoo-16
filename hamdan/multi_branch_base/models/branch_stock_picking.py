# -*- coding: utf-8 -*-
#############################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2022-TODAY Cybrosys Technologies(<https://www.cybrosys.com>)
#    Author: Cybrosys Techno Solutions(<https://www.cybrosys.com>)
#
#    You can modify it under the terms of the GNU LESSER
#    GENERAL PUBLIC LICENSE (LGPL v3), Version 3.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU LESSER GENERAL PUBLIC LICENSE (LGPL v3) for more details.
#
#    You should have received a copy of the GNU LESSER GENERAL PUBLIC LICENSE
#    (LGPL v3) along with this program.
#    If not, see <http://www.gnu.org/licenses/>.
#
#############################################################################

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class StockPicking(models.Model):
    """inherited stock.picking"""
    _inherit = "stock.picking"

    def button_validate(self):
        res = super(StockPicking, self).button_validate()
        for rec in self:
            if rec.branch_transfer_id and rec.branch_transfer_id.branch_to_id.location_id == rec.location_dest_id:
                body = _('Qty received from destination branch location')
                rec.branch_transfer_id.message_post(body=body)
            if rec.branch_transfer_id and rec.branch_transfer_id.picking_ids:
                if not any(rec.branch_transfer_id.picking_ids.filtered(lambda x: x.state != 'done')):
                    rec.branch_transfer_id.state = 'done'

        return res

    def _get_default_branch_id(self):
        if len(self.env.user.branch_ids) == 1:
            sp_company = self.company_id if self.company_id else self.env.company
            branch_ids = self.env.user.branch_ids
            branch = branch_ids.filtered(
                lambda branch: branch.company_id == sp_company)
            if branch:
                return branch
            else:
                return False
        return False

    branch_id = fields.Many2one("res.branch", string='Branch',
                                readonly=False, store=True,
                                compute="_compute_branch_id",
                                default=_get_default_branch_id)
    branch_transfer_id = fields.Many2one('branch.transfer')

    mail_sent = fields.Boolean(string='Send Mail', default=False)
    branch_picking = fields.Boolean(string="Branch Picking", default=False, compute="_compute_branch_picking")

    @api.depends('picking_type_id')
    def _compute_branch_picking(self):
        """method to compute branch picking"""
        for record in self:
            record.branch_picking = False
            if record.picking_type_id.code == 'branch':
                record.branch_picking = True

    def action_acknowledgement(self):
        """ Function for send acknowledgement mail"""
        mail_template = self.env.ref('multi_branch_base.picking_email_acknowledgment')
        if mail_template:
            mail_template.with_context(is_reminder=True).send_mail(
                self.id,
                force_send=True,
                raise_exception=False,
            )
        self.mail_sent = True

    def _compute_hide_pickign_type(self):
        """ recomputed hide picking type based on branch"""
        for rec in self:
            if rec.picking_type_id.code == 'branch':
                rec.hide_picking_type = False
            else:
                self.hide_picking_type = self.env.context.get('default_picking_type_id', False)

    @api.depends('picking_type_id', 'partner_id')
    def _compute_location_id(self):
        """ recomputed location for branch based on user branch"""
        for picking in self:
            picking = picking.with_company(picking.company_id)
            if picking.picking_type_id and picking.state == 'draft':
                if picking.picking_type_id.code == 'branch':
                    location_id = self.env.user.branch_id.location_id.id
                elif picking.picking_type_id.default_location_src_id:
                    location_id = picking.picking_type_id.default_location_src_id.id
                elif picking.partner_id:
                    location_id = picking.partner_id.property_stock_supplier.id
                else:
                    _customerloc, location_id = self.env['stock.warehouse']._get_partner_locations()

                if picking.picking_type_id.default_location_dest_id:
                    location_dest_id = picking.picking_type_id.default_location_dest_id.id
                elif picking.partner_id:
                    location_dest_id = picking.partner_id.property_stock_customer.id
                else:
                    location_dest_id, _supplierloc = self.env['stock.warehouse']._get_partner_locations()

                picking.location_id = location_id
                picking.location_dest_id = location_dest_id

    @api.depends('sale_id', 'purchase_id')
    def _compute_branch_id(self):
        """method to compute branch"""
        for record in self:
            record.branch_id = False
            if record.sale_id.branch_id:
                record.branch_id = record.sale_id.branch_id
            if record.purchase_id.branch_id:
                record.branch_id = record.purchase_id.branch_id


class StockPickingTypes(models.Model):
    """inherited stock picking type"""
    _inherit = "stock.picking.type"

    branch_id = fields.Many2one('res.branch', string='Branch', store=True,
                                related='warehouse_id.branch_id')

    code = fields.Selection(
        selection_add=[('branch', 'Branch')],
        ondelete={'branch': 'cascade'})
