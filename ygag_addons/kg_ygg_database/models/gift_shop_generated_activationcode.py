from datetime import date

from odoo import fields, models, api, _
from odoo.exceptions import UserError


class GiftShopGeneratedActivationCode(models.Model):
    _name = 'gift.shop.generated.activation.code'
    _rec_name = 'reference_id'
    _description = 'Gift Shop Generated Activation Code[corporates_generatedactivationcode]'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    ygg_record_id = fields.Integer("YGG Record Id", copy=False)
    name = fields.Char("Name", default="New", required=True, readonly=True)
    ygg_db_name = fields.Char("YGG DB Name")
    process_state = fields.Char("Process State")
    db_name = fields.Char("DB Name")
    sender_email = fields.Char("Sender Email")
    receiver_email = fields.Char("Receiver Email")
    reference_id = fields.Char("Reference")
    activation_code = fields.Char("Activation Code")
    status = fields.Selection([('created', 'Created'), ('utilised', 'Utilised'), ('accepted', 'Accepted'), ('paid', 'Paid'), ('expired', 'Expired'), ('cancelled', 'Cancelled')])
    created_on = fields.Datetime("Date Added")
    modified_on = fields.Datetime("Modified On")
    expiry_date = fields.Datetime("Expiry Date")
    sold_on = fields.Datetime("Sold On")

    activated_on = fields.Datetime("Activated On")
    created_by_id = fields.Many2one('res.partner', "Created By")
    brand_id = fields.Many2one('product.product', "Brand")
    country_id = fields.Many2one('res.country', "Country")
    currency_id = fields.Many2one('res.currency', "Currency")
    base_currency_id = fields.Many2one('res.currency', "Base Currency")
    corporate_id = fields.Many2one('res.partner', 'Corporate', domain="[('customer_rank', '>', 0)]")
    company_id = fields.Many2one('res.company', default=lambda self: self.env.user.company_id)
    code_order_id = fields.Integer("Code Order ID")
    order_id = fields.Integer("Order ID")
    commission_value = fields.Monetary("Commission Value")
    conversion_rate = fields.Float("Conversion Rate")
    amount = fields.Monetary("Amount")
    amount_in_aed = fields.Float("Amount In AED")
    amount_in_base_currency = fields.Float("Amount In Base Currency")
    sell_rate = fields.Float("Sell Rate")
    discount_fixed = fields.Float("Discount Fixed")
    discount_percentage = fields.Float("Discount Percentage")
    discounted_amount_in_aed = fields.Float("Discounted Amount In AED")
    is_utilized = fields.Boolean("Is Utilized")
    is_processed = fields.Boolean("Is Processed")
    activation_code_id = fields.Many2one('gift.shop.activation.code', string='Activation Code', compute="_compute_activation_code")
    corporate_categ_id = fields.Many2one(related="corporate_id.corporate_categ_id", string="Corporate Category")
    comm_calculated = fields.Boolean(default=False)
    entry_created = fields.Boolean(default=False)
    return_picking_id = fields.Many2one("stock.picking", string="Return Picking", copy=False)
    picking_id = fields.Many2one("stock.picking", string="Picking", copy=False)
    move_id = fields.Many2one('account.move', string="Entry", copy=False)
    state = fields.Selection([('pending', 'Pending'), ('completed', 'Completed'), ('invoice', 'Entry Created'),
                              ('entry_posted', 'Entry Posted'), ('cancelled', 'Cancelled')], string="Order Status",
                             default='pending', copy=False)
    check_order_status = fields.Boolean(compute="compute_order_status")

    @api.onchange('move_id')
    @api.depends('move_id')
    def compute_order_status(self):
        for rec in self:
            rec.check_order_status = True
            if not rec.move_id:
                rec.write({'state': 'pending'})
            elif not rec.move_id and rec.move_id.state == 'cancel':
                rec.write({'state': 'cancelled'})
            elif rec.move_id.state == 'draft':
                rec.write({'state': 'invoice'})
            elif rec.move_id.state == 'posted':
                rec.write({'state': 'entry_posted'})
            else:
                rec.write({'state': 'completed'})

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('gift.shop.generated.activation.code') or _('New')
        res = super(GiftShopGeneratedActivationCode, self).create(vals)
        return res

    def action_post_entries(self):
        ygg_so = self.env['gift.shop.generated.activation.code'].browse(self.env.context['active_ids'])
        for rec in ygg_so:
            if rec.move_id.state == 'draft':
                rec.move_id.action_post()
                rec.state = 'entry_posted'

    @api.depends('code_order_id')
    def _compute_activation_code(self):
        for rec in self:
            if rec.code_order_id:
                activation_code_id = self.env['gift.shop.activation.code'].search([('ygg_record_id', '=', int(rec.code_order_id))], limit=1)
                if activation_code_id:
                    rec.activation_code_id = activation_code_id.id
                else:
                    rec.activation_code_id = False
            else:
                rec.activation_code_id = False

    def action_create_entry(self):
        if self.env.context.get('active_ids'):
            ygg_so = self.env['gift.shop.generated.activation.code'].browse(self.env.context['active_ids']).filtered(lambda x: not x.entry_created)
        else:
            ygg_so = self.filtered(lambda x: not x.entry_created)

        if ygg_so:
            #add prepaid/postpaid and company restriction and remove corporate restriction
            partners = ygg_so.mapped('corporate_id')
            corporate_categ_ids = ygg_so.mapped('corporate_categ_id')
            lines = []
            for partner in partners:
                if not partner.customer_type:
                    raise UserError(
                        _("Missing customer type!"))
                if not partner.base_currency_id:
                    raise UserError(
                        _('Please configure base currency for %s ' % partner.name))
                for categ in corporate_categ_ids:
                    if not categ.property_account_income_id:
                        raise UserError(
                            _('Please configure income account for the corporate category "%s" ' % categ.name))
                    if not categ.property_account_expense_id:
                        raise UserError(
                            _('Please configure expense account for the corporate category "%s" ' % categ.name))
                    categ_ygg_so = ygg_so.filtered(lambda x: x.corporate_categ_id.id == categ.id and x.corporate_id.id == partner.id)
                    currency = categ_ygg_so.mapped('currency_id')
                    loc_amount = 0
                    com_categ_amount = 0
                    for c in currency:
                        c_ygg_so_line = categ_ygg_so.filtered(lambda x: x.currency_id.id == c.id)
                        c_amount = sum(c_ygg_so_line.mapped('amount'))

                        if partner.base_currency_id.id != c.id:
                            loc_amount += c._convert(c_amount, partner.base_currency_id, self.env.company, date.today())
                        else:
                            loc_amount += c_amount
                        if self.env.company.currency_id.id != c.id:
                            com_categ_amount += c._convert(c_amount, self.env.company.currency_id,
                                                                            self.env.company, date.today())
                        else:
                            com_categ_amount += c_amount
                    if com_categ_amount:
                        lines.append((0, 0, {
                            'name': 'Income',
                            'account_id': categ.property_account_income_id.id,
                            'credit': com_categ_amount,
                            'debit': 0.0,
                            'currency_id': partner.base_currency_id.id,
                            'amount_currency': -1 * loc_amount,
                            'partner_id': partner.id,
                        }))
                        lines.append((0, 0, {
                            'name': 'Cost of Revenue',
                            'account_id': categ.property_account_expense_id.id,
                            'debit': com_categ_amount,
                            'credit': 0.0,
                            'currency_id': partner.base_currency_id.id,
                            'amount_currency': loc_amount,
                            'partner_id': partner.id,
                        }))

                retailers = ygg_so.filtered(lambda x: x.corporate_id.id == partner.id).mapped('brand_id').mapped('retailer_id')
                tot_loc_amount = 0
                tot_com_categ_amount = 0
                tot_partner_payable_com = 0
                for retailer in retailers:
                    if not retailer.base_currency_id:
                        raise UserError(
                            _('Please configure base currency for %s ' % retailer.name))
                    retailer_ygg_so_line = ygg_so.filtered(lambda x: x.brand_id.retailer_id.id == retailer.id)
                    currency = retailer_ygg_so_line.mapped('currency_id')
                    amount_payable_com = 0
                    amount_payable_loc = 0
                    partner_payable_com = 0
                    for c in currency:
                        c_ygg_so_line = retailer_ygg_so_line.filtered(lambda x: x.currency_id.id == c.id)
                        c_amount = sum(c_ygg_so_line.mapped('amount'))
                        if retailer.base_currency_id.id != c.id:
                            amount_payable_loc += c._convert(c_amount, retailer.base_currency_id, self.env.company, date.today())
                        else:
                            amount_payable_loc += c_amount
                        if self.env.company.currency_id.id != c.id:
                            amount_payable_com += c._convert(c_amount, self.env.company.currency_id,
                                                           self.env.company, date.today())
                        else:
                            amount_payable_com += c_amount

                        if partner.base_currency_id.id != c.id:
                            partner_payable_com += c._convert(c_amount, self.env.company.currency_id,
                                                           self.env.company, date.today())
                        else:
                            partner_payable_com += c_amount
                    tot_loc_amount += amount_payable_loc
                    tot_com_categ_amount += amount_payable_com
                    tot_partner_payable_com += partner_payable_com
                    if amount_payable_com:
                        lines.append((0, 0, {
                            'name': 'Merchant Payable Clearing',
                            'account_id': retailer.base_currency_id.payable_clearing_acc_id.id,
                            'partner_id': retailer.id,
                            'credit': amount_payable_com,
                            'debit': 0.0,
                            'currency_id': retailer.base_currency_id.id,
                            'amount_currency': -1 * amount_payable_loc,
                        }))
                if tot_com_categ_amount:
                    if partner.customer_type in ['pre_paid', 'special']:

                        lines.append((0, 0, {
                                    'name': 'Advance from Customers',
                                    'account_id': partner.get_currency_account('advance'),
                                    'partner_id': partner.id,
                                    'debit': tot_com_categ_amount,
                                    'credit': 0.0,
                                    'currency_id': partner.base_currency_id.id,
                                    'amount_currency': tot_partner_payable_com,
                                }))
                    else:
                        lines.append((0, 0, {
                                'name': 'Account Receivable',
                                'account_id': partner.get_currency_account('receivable'),
                                'partner_id': partner.id,
                                'debit': tot_com_categ_amount,
                                'credit': 0.0,
                                'currency_id': partner.base_currency_id.id,
                                'amount_currency': tot_partner_payable_com,
                            }))

            move = self.env['account.move'].create({
                'move_type': 'entry',
                'is_ygg_entry': True,
                'ref': ",".join(ygg_so.mapped('name')) + "[Recording of Sales]",
                'journal_id': self.env.company.reward_sales_journal_id.id,
                # 'reward_order_id': self.id,
                'date': date.today(),
                'line_ids': lines
            })
            # move.action_post() #manual posting
            ygg_so.create_picking()
            ygg_so.return_picking_id = False
            ygg_so.write({'move_id': move.id,
                          'entry_created': True})

    def action_view_ret_picking(self):
        action = self.env.ref('stock.action_picking_tree_all').sudo().read()[0]
        form_view = [(self.env.ref('stock.view_picking_form').sudo().id, 'form')]
        if 'views' in action:
            action['views'] = form_view + [(state, view) for state, view in action['views'] if view != 'form']
        else:
            action['views'] = form_view
        action['res_id'] = self.return_picking_id.sudo().id
        return action

    def view_entry(self):
        self.ensure_one()
        if self.move_id:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Entry',
                'view_mode': 'form',
                'res_id': self.move_id.id,
                'res_model': 'account.move',
                'context': "{'create': False}"
            }

    def action_view_picking(self):
        action = self.env.ref('stock.action_picking_tree_all').sudo().read()[0]
        form_view = [(self.env.ref('stock.view_picking_form').sudo().id, 'form')]
        if 'views' in action:
            action['views'] = form_view + [(state, view) for state, view in action['views'] if view != 'form']
        else:
            action['views'] = form_view
        action['res_id'] = self.picking_id.sudo().id
        return action

    def create_picking(self):
        for rec in self:
            out_pick = self.env['stock.picking.type'].sudo().search(
                [('code', '=', 'outgoing'), ('company_id', '=', self.env.company.id)], limit=1)
            out_picking = self.env['stock.picking'].sudo().create({
                'location_id': out_pick.sudo().default_location_src_id.id,
                'location_dest_id': out_pick.sudo().default_location_dest_id.id,
                'picking_type_id': out_pick.sudo().id,
                'origin': rec.name,
                'partner_id': rec.corporate_id.id,
                'immediate_transfer': False,
                'company_id': out_pick.company_id.id,
            })
            self.env['stock.move'].sudo().create({
                'name': rec.brand_id.name,
                'product_id': rec.brand_id.id,
                'product_uom_qty': 1,
                'quantity_done': 1,
                'picking_id': out_picking.id,
                'picking_type_id': out_pick.sudo().id,
                'location_id': out_pick.sudo().default_location_src_id.id,
                'location_dest_id': out_pick.sudo().default_location_dest_id.id,
            })
            out_picking.action_confirm()
            out_picking.button_validate()
            rec.picking_id = out_picking.id

    def create_return(self):
        for rec in self:
            if rec.picking_id:
                ret_out_pick = self.env['stock.picking.type'].sudo().search(
                    [('code', '=', 'outgoing'), ('company_id', '=', self.env.company.id)], limit=1).return_picking_type_id
                out_picking = self.env['stock.picking'].sudo().create({
                    'location_id': ret_out_pick.sudo().default_location_src_id.id,
                    'location_dest_id': ret_out_pick.sudo().default_location_dest_id.id,
                    'picking_type_id': ret_out_pick.sudo().id,
                    'origin': 'Return of ' + rec.picking_id.name,
                    'partner_id': rec.corporate_id.id,
                    'immediate_transfer': False,
                    'company_id': ret_out_pick.company_id.id,

                })
                self.env['stock.move'].sudo().create({
                    'name': rec.brand_id.name,
                    'product_id': rec.brand_id.id,
                    'product_uom_qty': 1,
                    'quantity_done': 1,
                    'picking_id': out_picking.id,
                    'picking_type_id': ret_out_pick.sudo().id,
                    'location_id': ret_out_pick.sudo().default_location_src_id.id,
                    'location_dest_id': ret_out_pick.sudo().default_location_dest_id.id,
                })
                out_picking.action_confirm()
                out_picking.button_validate()

                rec.return_picking_id = out_picking.id

    def action_reset(self):
        self.move_id.button_draft()
        self.move_id.button_cancel()
        self.create_return()
        self.write({
            'entry_created': False,
            'move_id': False,
        })




