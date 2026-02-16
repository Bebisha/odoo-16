from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_utils, float_compare
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES


class StockInventory(models.Model):
    _name = "stock.inventory"
    _rec_name = 'name'
    _description = "Inventory"
    _inherit = ['mail.thread', 'mail.activity.mixin', 'approval.mixin']

    @api.model
    def _selection_filter(self):
        """ Get the list of filter allowed according to the options checked
        in 'Settings\Warehouse'. """
        res_filter = [
            ('none', _('All products')),
            ('category', _('One product category')),
            ('product', _('One product only')),
            ('partial', _('Select products manually'))]
        return res_filter

    name = fields.Char(string='Inventory Reference', readonly=True, required=True,
                       states={'draft': [('readonly', False)]})
    date = fields.Datetime(string='Inventory Date', readonly=True, required=True, default=fields.Datetime.now,
                           help="If the inventory adjustment is not validated, date at which the theoritical quantities have been checked.\n"
                                "If the inventory adjustment is validated, date at which the inventory adjustment has been validated.")
    company_id = fields.Many2one('res.company', string='Company', required=True, readonly=True,
                                 default=lambda self: self.env.company)

    state = fields.Selection(string='Status', selection=[
        ('draft', 'Draft'),
        ('cancel', 'Cancelled'),
        ('confirm', 'In Progress'),
        ('done', 'Validated')],
                             copy=False, index=True, readonly=True,
                             default='draft')
    location_id = fields.Many2one('stock.location', "Location")

    category_id = fields.Many2one('product.category', string="Product Category",
                                  help="Specify Product Category to focus your inventory on a particular Category."
                                  )
    product_id = fields.Many2one(comodel_name='product.product', string='Product',
                                 help="Specify Product to focus your inventory on a particular Product.")
    package_id = fields.Many2one('stock.quant.package', string='Package',
                                 help="Specify Pack to focus your inventory on a particular Pack.")
    partner_id = fields.Many2one('res.partner', string='Partner', readonly=True, tracking=True,
                                 help="Specify Owner to focus your inventory on a particular Owner.")
    line_ids = fields.One2many(
        'stock.inventory.line', 'inventory_id', string='Inventories',
        copy=True, readonly=False,
        states={'done': [('readonly', True)]})

    lot_id = fields.Many2one('stock.lot', string='Inventoried Lot/Serial Number',
                             copy=False, readonly=True, states={'draft': [('readonly', False)]},
                             help="Specify Lot/Serial Number to focus your inventory on a particular Lot/Serial Number.")
    filter = fields.Selection(string='Inventory of', selection=[
        ('none', _('All products')),
        ('category', _('One product category')),
        ('product', _('One product only')),
        ('partial', _('Select products manually'))],
                              required=True,
                              default='none',
                              help="If you do an entire inventory, you can choose 'All Products' and it will prefill the inventory with the current stock.  If you only do some products  "
                                   "(e.g. Cycle Counting) you can choose 'Manual Selection of Products' and the system won't propose anything.  You can also let the "
                                   "system propose for a single product / lot /... ")
    total_qty = fields.Float('Total Quantity')

    exhausted = fields.Boolean('Include Exhausted Products', readonly=True, states={'draft': [('readonly', False)]})
    line_count = fields.Integer('Line Count', compute="compute_line_count", store=True)
    move_ids = fields.One2many(
        'stock.move', 'inventory_id', string='Created Moves')

    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_request = fields.Boolean(string="Is Request")
    update_cost = fields.Boolean(string="Update cost", default=False)

    @api.onchange('filter')
    def _onchange_filter(self):
        if self.filter not in ('product', 'product_owner'):
            self.product_id = False
        if self.filter != 'lot':
            self.lot_id = False
        if self.filter not in ('owner', 'product_owner'):
            self.partner_id = False
        if self.filter != 'pack':
            self.package_id = False
        if self.filter != 'category':
            self.category_id = False
        if self.filter != 'product':
            self.exhausted = False
        if self.filter == 'product':
            self.exhausted = True
            if self.product_id:
                return {'domain': {'product_id': [('product_tmpl_id', '=', self.product_id.product_tmpl_id.id)]}}

    @api.depends('state')
    def compute_line_count(self):
        stock_quant = self.env['stock.quant']
        for rec in self:
            rec.line_count = stock_quant.search_count([('stock_inventory_id', '=', rec.id)])

    def _default_location_id(self):
        company_id = self.env.context.get('default_company_id') or self.env.company.id
        warehouse = self.env['stock.warehouse'].search([('company_id', '=', company_id)], limit=1)
        if warehouse:
            return warehouse.lot_stock_id.id
        else:
            return None

    def action_start(self):
        for inventory in self.filtered(lambda x: x.state not in ('done', 'cancel')):
            vals = {'state': 'confirm', 'date': self.date}
            if (inventory.filter != 'partial') and not inventory.line_ids:
                vals.update(
                    {'line_ids': [(0, 0, line_values) for line_values in inventory._get_inventory_lines_values()]})
            inventory.write(vals)

    def _get_inventory_lines_values(self):
        # TDE CLEANME: is sql really necessary ? I don't think so
        locations = self.env['stock.location'].search([('id', 'in', [self._default_location_id()])])
        if self.location_id:
            locations = self.env['stock.location'].search([('id', 'child_of', [self.location_id.id])])

        domain = ' location_id in %s AND quantity != 0 AND active = TRUE'
        args = (tuple(locations.ids),)

        vals = []
        Product = self.env['product.product'].sudo()
        # Empty recordset of products available in stock_quants
        quant_products = self.env['product.product']
        # Empty recordset of products to filter
        products_to_filter = self.env['product.product']

        # case 0: Filter on company
        if self.company_id:
            domain += ' AND company_id = %s'
            args += (self.company_id.id,)

        # case 1: Filter on One owner only or One product for a specific owner
        if self.partner_id:
            domain += ' AND owner_id = %s'
            args += (self.partner_id.id,)
        # case 2: Filter on One Lot/Serial Number
        if self.lot_id:
            domain += ' AND lot_id = %s'
            args += (self.lot_id.id,)
        # case 3: Filter on One product
        if self.product_id:
            domain += ' AND product_id = %s'
            args += (self.product_id.id,)
            products_to_filter |= self.product_id
        # case 4: Filter on A Pack
        if self.package_id:
            domain += ' AND package_id = %s'
            args += (self.package_id.id,)
        # case 5: Filter on One product category + Exahausted Products
        if self.category_id:
            categ_products = Product.search([('categ_id', 'child_of', self.category_id.id)])
            domain += ' AND product_id = ANY (%s)'
            args += (categ_products.ids,)
            products_to_filter |= categ_products
        self.env.cr.execute("""SELECT product_id, sum(quantity) as product_qty, location_id, lot_id as prod_lot_id, package_id, owner_id as partner_id
            FROM stock_quant
            LEFT JOIN product_product
            ON product_product.id = stock_quant.product_id
            WHERE %s
            GROUP BY product_id, location_id, lot_id, package_id, partner_id """ % domain, args)

        for product_data in self.env.cr.dictfetchall():
            # replace the None the dictionary by False, because falsy values are tested later on
            for void_field in [item[0] for item in product_data.items() if item[1] is None]:
                product_data[void_field] = False
            product_data['theoretical_qty'] = product_data['product_qty']
            if product_data['product_id']:
                product_data['product_uom_id'] = Product.browse(product_data['product_id']).uom_id.id
                product_data['price'] = Product.browse(product_data['product_id']).standard_price
                quant_products |= Product.browse(product_data['product_id'])
            vals.append(product_data)
        if self.exhausted:
            exhausted_vals = self._get_exhausted_inventory_line(products_to_filter, quant_products)
            vals.extend(exhausted_vals)
        return vals

    def _get_exhausted_inventory_line(self, products, quant_products):
        '''
        This function return inventory lines for exausted products
        :param products: products With Selected Filter.
        :param quant_products: products available in stock_quants
        '''
        vals = []
        exhausted_domain = [('type', 'not in', ('service', 'consu', 'digital'))]
        if products:
            exhausted_products = products - quant_products
            exhausted_domain += [('id', 'in', exhausted_products.ids)]
        else:
            exhausted_domain += [('id', 'not in', quant_products.ids)]
        exhausted_products = self.env['product.product'].search(exhausted_domain)
        for product in exhausted_products:
            vals.append({
                'inventory_id': self.id,
                'product_id': product.id,
                'location_id': self.location_id.id,
                'product_uom_id': product.uom_po_id.id,
            })
        return vals

    def action_start2(self):
        stock_quant = self.env['stock.quant'].sudo()
        products = None
        for rec in self:
            if rec.filter == 'none':
                products = self.env['product.product'].search([('detailed_type', '=', 'product')])
            elif rec.filter == 'category':
                products = self.env['product.product'].search([('categ_id', 'child_of', self.category_id.id)])
            elif rec.filter == 'product':
                products = rec.product_id
            elif rec.filter == 'partial':
                products = None
            for product in products:
                stock_quant = stock_quant.with_context(inventory_mode=False, no_at_date=True).create({
                    'location_id': rec._default_location_id(),
                    'product_id': product.id,
                    'inventory_quantity': 1,
                    'stock_inventory_id': rec.id})

            rec.write({'state': 'confirm'})

    def action_validate(self):
        stock_quant = self.env['stock.quant'].sudo()
        self._action_done()
        self.line_ids._check_company()
        self._check_company()
        for inventory in self:
            for line in inventory.line_ids:
                stock_quant = stock_quant.with_context(inventory_mode=False, no_at_date=True).create({
                    'location_id': line.location_id.id,
                    'product_id': line.product_id.id,
                    'inventory_quantity': line.product_qty,
                    'stock_inventory_id': self.id,
                    'quantity': line.theoretical_qty,
                    'inventory_date': inventory.date,
                    'accounting_date': inventory.date
                })
                stock_quant._apply_inventory()
                if inventory.update_cost:
                    line.product_id.standard_price = line.price
            # inventory.line_ids._generate_moves()
            # inventory.move_ids._get_related_invoices()

    def _action_done(self):
        negative = next((line for line in self.mapped('line_ids') if
                         line.product_qty < 0 and line.product_qty != line.theoretical_qty), False)
        if negative:
            raise UserError(_(
                'You cannot set a negative product quantity in an inventory line:\n\t%s - qty: %s',
                negative.product_id.display_name,
                negative.product_qty
            ))
        self.action_check()
        self.write({'state': 'done', 'date': self.date})
        self.post_inventory()
        return True

    def post_inventory(self):
        # The inventory is posted as a single step which means quants cannot be moved from an internal location to another using an inventory
        # as they will be moved to inventory loss, and other quants will be created to the encoded quant location. This is a normal behavior
        # as quants cannot be reuse from inventory location (users can still manually move the products before/after the inventory if they want).
        self.mapped('move_ids').filtered(lambda move: move.state != 'done')._action_done()
        return True

    def action_check(self):
        """ Checks the inventory and computes the stock move to do """
        # tde todo: clean after _generate_moves
        for inventory in self.filtered(lambda x: x.state not in ('done', 'cancel')):
            # first remove the existing stock moves linked to this inventory
            inventory.with_context(prefetch_fields=False).mapped('move_ids').unlink()
            inventory.line_ids._generate_moves()

    def action_reset_product_qty(self):
        self.mapped('line_ids').write({'product_qty': 0})

    def action_cancel_draft(self):
        self.mapped('move_ids')._action_cancel()
        self.write({'line_ids': [(5,)], 'state': 'draft'})

    def action_view_stock_quant_tree(self):
        stock_quant = self.env['stock.quant']
        quants = stock_quant.search([('stock_inventory_id', 'in', self.ids)])
        ctx = dict(self.env.context or {})
        action = {
            'name': _('Inventory Adjustments'),
            'view_mode': 'list',
            'view_id': self.env.ref('stock.view_stock_quant_tree_inventory_editable').id,
            'res_model': 'stock.quant',
            'type': 'ir.actions.act_window',
            'context': ctx,
            'domain': [('stock_inventory_id', 'in', self.ids)]}
        return action

    def request(self):
        res = super(StockInventory, self).request()
        self.is_request = True
        return res


    def approve(self):
        res = super(StockInventory, self).approve()
        approval_level = self.approval_id.approval_lines
        for rec in approval_level:
            if self.is_done:
                self.action_validate()
        return res



class InventoryLine(models.Model):
    _name = "stock.inventory.line"
    _description = "Inventory Line"
    _order = "product_id, inventory_id, location_id, prod_lot_id"

    inventory_id = fields.Many2one(
        'stock.inventory', 'Inventory',
        index=True, ondelete='cascade')
    partner_id = fields.Many2one('res.partner', 'Owner')
    product_id = fields.Many2one(
        'product.product', 'Product',
        domain=[('type', '=', 'product')],
        index=True, required=True)
    product_uom_id = fields.Many2one(
        'uom.uom', 'Product Unit of Measure',
    )
    product_uom_category_id = fields.Many2one(string='Uom category', related='product_uom_id.category_id',
                                              readonly=True)
    product_qty = fields.Float(
        'Checked Quantity',
        digits='Product Unit of Measure', default=0)
    location_id = fields.Many2one(
        'stock.location', 'Location',
        index=True, )
    package_id = fields.Many2one(
        'stock.quant.package', 'Pack', index=True)
    prod_lot_id = fields.Many2one(
        'stock.lot', 'Lot/Serial Number',
        domain="[('product_id','=',product_id)]")
    company_id = fields.Many2one(
        'res.company', 'Company', related='inventory_id.company_id',
        index=True, readonly=True, store=True)
    # TDE FIXME: necessary ? -> replace by location_id
    state = fields.Selection(
        'Status', related='inventory_id.state', readonly=True)
    theoretical_qty = fields.Float(
        'Theoretical Quantity', compute='_compute_theoretical_qty',
        digits='Product Unit of Measure', readonly=True, store=True)
    inventory_location_id = fields.Many2one(
        'stock.location', 'Inventory Location', related='inventory_id.location_id', related_sudo=False, readonly=False)
    product_tracking = fields.Selection('Tracking', related='product_id.tracking', readonly=True)
    price = fields.Float('Price')  # , readonly=False, related='product_id.standard_price')

    @api.onchange('product_id')
    def _get_inventory_details(self):
        """If Inventory of is Select product Manually, automatically load UOM and Location while select product"""
        for line in self:
            if line.inventory_id.filter == 'partial':
                if line.product_id:
                    line.product_uom_id = line.product_id.uom_po_id.id
                    line.location_id = line.inventory_id.location_id.id
            if line.product_id:
                line.price = line.product_id.standard_price

    def _get_move_values(self, qty, location_id, location_dest_id, out):
        self.ensure_one()
        return {
            'name': _('INV:') + (self.inventory_id.name or ''),
            'product_id': self.product_id.id,
            'product_uom': self.product_uom_id.id,
            'product_uom_qty': self.product_qty - self.theoretical_qty,
            'date': self.inventory_id.date,
            'company_id': self.inventory_id.company_id.id,
            'inventory_id': self.inventory_id.id,
            'state': 'confirmed',
            'restrict_partner_id': self.partner_id.id,
            'location_id': location_id,
            'location_dest_id': location_dest_id,
            'is_inventory': True,
            'price_unit': self.price,
            'move_line_ids': [(0, 0, {
                'product_id': self.product_id.id,
                'lot_id': self.prod_lot_id.id,
                'reserved_uom_qty': 0,  # bypass reservation here
                'product_uom_id': self.product_uom_id.id,
                'qty_done':  self.product_qty - self.theoretical_qty,
                'package_id': out and self.package_id.id or False,
                'result_package_id': (not out) and self.package_id.id or False,
                'location_id': location_id,
                'location_dest_id': location_dest_id,
                'owner_id': self.partner_id.id,
            })]
        }

    def _generate_moves(self):
        vals_list = []
        for line in self:
            if float_utils.float_compare(line.theoretical_qty, line.product_qty,
                                         precision_rounding=line.product_id.uom_id.rounding) == 0:
                continue
            diff = line.theoretical_qty - line.product_qty
            if diff < 0:  # found more than expected
                vals = line._get_move_values(abs(diff), line.product_id.property_stock_inventory.id,
                                             line.location_id.id, False)
            else:
                vals = line._get_move_values(abs(diff), line.location_id.id,
                                             line.product_id.property_stock_inventory.id, True)
            vals_list.append(vals)
        return self.env['stock.move'].with_context(inventory_mode=False).create(vals_list)


class StockMove(models.Model):
    _inherit = 'stock.move'

    inventory_id = fields.Many2one('stock.inventory', 'Inventory')
