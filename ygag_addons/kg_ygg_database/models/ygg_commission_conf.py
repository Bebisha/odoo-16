import base64
from datetime import datetime, date
from ..services.core.utils import convert_to_utc


import psycopg2

from odoo.exceptions import UserError, ValidationError
import psycopg2
from mysql import connector
from odoo import api, fields, models, _
import logging

from odoo.tools import float_repr

logger = logging.getLogger(__name__)
import psycopg2.extensions


class PsycoConnection(psycopg2.extensions.connection):
    def lobject(*args, **kwargs):
        pass


class YggCommissionConf(models.Model):
    _name = "ygg.commission.conf"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "YGG Commission Conf"
    _rec_name = "vendor_id"
    _order = "id desc"

    def _get_month(self):
        today = date.today()
        month = today.strftime('%B')
        year = today.year
        return month + ' ' + str(year)

    vendor_id = fields.Many2one('res.partner', string="Retailer", domain="[('supplier_rank', '>', 0)]")
    name = fields.Char('Number', default='New', copy=False)
    month = fields.Char('Month', default=_get_month)
    commission_type = fields.Selection(
        [('percentage', 'Percentage'), ('fixed', 'Fixed'), ('fixed_percentage', 'Fixed Percentage'),
         ('denomination', 'Denomination'), ('deduct_percentage', 'Deduct Amount & Percentage')])
    product_type = fields.Selection(related='vendor_id.inventory_category')
    state = fields.Selection(
        [('draft', 'Draft'), ('posted', 'Posted'), ('paid', 'Paid'), ('cancel', 'Canceled')], default='draft')
    start_date = fields.Date("Start Date")
    end_date = fields.Date("End Date")
    total_commission = fields.Monetary("Total Commission", compute="_compute_totals")
    total_vat_payable = fields.Monetary("Total Vat Payable", compute="_compute_totals")
    total_redemption = fields.Monetary("Total", compute="_compute_totals")
    total_payable = fields.Monetary("Total Payable", compute="_compute_payable")
    base_total_commission = fields.Monetary("Total Commission", compute="_compute_totals")
    base_total_vat_payable = fields.Monetary("Total Vat Payable", compute="_compute_totals")
    base_total_redemption = fields.Monetary("Total", compute="_compute_totals")
    base_total_payable = fields.Monetary("Total Payable", compute="_compute_payable")
    currency_id = fields.Many2one('res.currency', string='Odoo Currency',
                                  default=lambda self: self.env.company.currency_id)
    base_currency_id = fields.Many2one('res.currency', related="vendor_id.base_currency_id", string='Base Currency')
    product_ids = fields.Many2many('product.product', string="Products")
    ygg_orders_order = fields.Many2many('ygg.orders.order', string="YGG Sale Orders", compute="_compute_sale_orders")
    commission_line_ids = fields.One2many('ygg.commission.line', 'commission_conf_id', string="Commission Line")
    redemption_line_ids = fields.One2many('ygg.redemption.line', 'commission_conf_id', string="Redemption Line")
    invoice_ids = fields.Many2many("account.move", copy=False)
    journal_id = fields.Many2one('account.journal', 'Bank Journal', domain="[('company_id', '=', company_id),('type', '=', 'bank')]")
    group_gift_ids = fields.Many2many('gift.contribution.line', string='Group Gift Ids')
    gift_shop_ids = fields.Many2many('gift.shop.generated.activation.code', string='Gift Shop Orders')
    gift_shop_line_ids = fields.Many2many('gift.shop.order.line', string='Gift Shop Orders')
    company_id = fields.Many2one('res.company', 'Company', help="Company",
                                 default=lambda self: self.env.company)
    my_rewards_ids = fields.Many2many('my.rewards.order.line', string="My Rewards Ids")
    rewards_ids = fields.Many2many('orders.order.line', string="Rewards Ids")
    ecom_ids = fields.Many2many('ecom.orders.line', string="ECOM Ids")
    legacy_line_ids = fields.Many2many('legacy.gift.line', string="Legacy Ids")
    payment_id = fields.Many2one('account.payment', string='Payment', copy=False)
    taxable_account_id = fields.Many2one('account.account', related="vendor_id.taxable_account_id", string='Taxable Account')
    nontaxable_account_id = fields.Many2one('account.account', related="vendor_id.nontaxable_account_id", string='Non-Taxable Account')
    payable_tax_id = fields.Many2one('account.tax', string='Payable Tax', domain="[('type_tax_use', '=', 'purchase')]")
    merchant_type = fields.Selection("Merchant Type", related="vendor_id.customer_type")
    payment_term_id = fields.Many2one(
        comodel_name='account.payment.term',
        string="Payment Terms",
        store=True, readonly=False, check_company=True,
        # Unrequired company
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]")

    qr_code_str = fields.Char(string='Zatka QR Code', compute='compute_generate_qr')

    def compute_generate_qr(self):
        def get_qr_encoding(tag, field):
            company_name_byte_array = field.encode()
            company_name_tag_encoding = tag.to_bytes(length=1, byteorder='big')
            company_name_length_encoding = len(company_name_byte_array).to_bytes(length=1, byteorder='big')
            return company_name_tag_encoding + company_name_length_encoding + company_name_byte_array

        qr_code_str = ''
        for record in self:
            if record.start_date and self.company_id.vat:
                seller_name_enc = get_qr_encoding(1, self.company_id.display_name)
                company_vat_enc = get_qr_encoding(2, self.company_id.vat)
                inv_datetime = datetime.combine(record.start_date, datetime.min.time())
                time_sa = fields.Datetime.context_timestamp(self.with_context(tz='Asia/Riyadh'), inv_datetime)
                timestamp_enc = get_qr_encoding(3, time_sa.isoformat())
                invoice_total_enc = get_qr_encoding(4, float_repr(abs(record.total_payable), 2))
                total_vat_enc = get_qr_encoding(5, float_repr(abs(record.total_vat_payable), 2))

                str_to_encode = seller_name_enc + company_vat_enc + timestamp_enc + invoice_total_enc + total_vat_enc
                qr_code_str = base64.b64encode(str_to_encode).decode()
            record.qr_code_str = qr_code_str

    def fetch_all_dates(self):
        start_date = self.start_date
        end_date = self.end_date

        # REWARDS
        database = self.env['ygg.config'].search([('db_name', '=', 'ygag_rewards_db')], limit=1)
        con = psycopg2.connect(
                host=database.url,
                user=database.login,
                password=database.password,
                database=database.db_name,
                port=database.port_no
            )

        cur = con.cursor()
        my_query = "SELECT gift_id,commission_revenue,redeemed_on FROM corporates_giftreport WHERE redeemed_on BETWEEN '" + str(start_date) + " 00:00:00' AND '" + str(end_date) + " 23:59:59'"
        cur.execute(my_query)
        columns = [column[0] for column in cur.description]
        order_line = []
        for row in cur.fetchall():
            order_line.append(dict(zip(columns, row)))
        commission_amount = 0
        for oline in order_line:
            commission_amount += oline['commission_revenue']['amount_local_currency']
            redeemed_on = oline['redeemed_on']
            cur.execute(
                'SELECT id,fulfilled_on FROM corporates_gift WHERE id = ' + str(int(oline['gift_id'])))
            for k in cur.fetchall():
                order_line = self.env['orders.order.line'].search([('ygg_record_id', '=', oline['gift_id'])])
                order_line.write({'redemption_date': redeemed_on, 'fulfilled_on': k[1]})
                logger.info("Rewards Order Line : %s, %s, %s" % (order_line, redeemed_on, k[1]))

        my_query = "SELECT id,fulfilled_on FROM corporates_gift WHERE fulfilled_on BETWEEN '" + str(start_date) + " 00:00:00' AND '" + str(end_date) + " 23:59:59'"
        cur.execute(my_query)
        columns = [column[0] for column in cur.description]
        order_line = []
        for row in cur.fetchall():
            order_line.append(dict(zip(columns, row)))
        for oline in order_line:
            cur.execute(
                'SELECT commission_revenue,redeemed_on FROM corporates_giftreport WHERE gift_id = ' + str(int(oline['id'])))
            commission_amount = 0
            redeemed_on = False
            for k in cur.fetchall():
                commission_amount += k[0]['amount_local_currency']
                redeemed_on = k[1]
            order_line = self.env['orders.order.line'].search([('ygg_record_id', '=', oline['id'])])
            order_line.write({'redemption_date': redeemed_on, 'fulfilled_on': oline['fulfilled_on']})
            logger.info("Rewards Order Line : %s, %s, %s" % (order_line, redeemed_on, oline['fulfilled_on']))

        # # MY REWARDS
        database = self.env['ygg.config'].search([('db_name', '=', 'ygag_myrewards_db')],
                                                 limit=1)
        con = psycopg2.connect(
            host=database.url,
            user=database.login,
            password=database.password,
            database=database.db_name,
            port=database.port_no
        )

        cur = con.cursor()

        my_query = "SELECT id,fulfilled_on FROM corporates_gift WHERE fulfilled_on BETWEEN '" + str(
            start_date) + " 00:00:00' AND '" + str(end_date) + " 23:59:59'"
        cur.execute(my_query)
        columns = [column[0] for column in cur.description]
        order_line = []
        for row in cur.fetchall():
            order_line.append(dict(zip(columns, row)))
        for oline in order_line:
            order_line = self.env['my.rewards.order.line'].search([('ygg_record_id', '=', oline['id'])])
            order_line.write({'fulfilled_on': oline['fulfilled_on']})
            logger.info("My Rewards Order : %s" % (order_line))

        # #ECOM GIFT
        database = self.env['ygg.config'].search([('db_name', '=', 'ygag_ecom_gifts_db')],limit=1)
        con = psycopg2.connect(
            host=database.url,
            user=database.login,
            password=database.password,
            database=database.db_name,
            port=database.port_no
        )

        cur = con.cursor()

        my_query = ("SELECT gifts_gift.id AS gift_id,sold_on,orders_order.order_id AS order_id FROM gifts_gift "
                    "LEFT JOIN orders_order_item_gifts ON gifts_gift.id = orders_order_item_gifts.gift_id "
                    "LEFT JOIN orders_order_item ON orders_order_item_gifts.orderitem_id = orders_order_item.id "
                    "LEFT JOIN orders_order ON orders_order.id = orders_order_item.order_id WHERE sold_on BETWEEN '" + str(start_date) + " 00:00:00' AND '" + str(end_date) + " 23:59:59'")
        cur.execute(my_query)
        columns = [column[0] for column in cur.description]
        ecom_gifts = []
        for row in cur.fetchall():
            ecom_gifts.append(dict(zip(columns, row)))

        for g in ecom_gifts:
            gift = self.env['ecom.gifts'].search([('ygg_record_id', '=', g['gift_id'])])
            gift.write({'sold_on': g['sold_on'],
                        'order_id': g['order_id']})
            ecom_order = self.env['ecom.orders'].search([('number', '=', g['order_id'])])
            ecom_order.write({'sold_on': g['sold_on']})
            logger.info("ECOM GIFT : %s" % (ecom_order))

        # #WHITE LABEL ORDER
        legacy_database = self.env['ygg.config'].search([('db_name', '=', 'yougotagiftdb_xtradb')],
                                                 limit=1)
        mydb = connector.connect(
            host=legacy_database.url,
            user=legacy_database.login,
            password=legacy_database.password,
            database=legacy_database.db_name)
        cur = mydb.cursor()
        my_query = (
                "SELECT so.id,ygg.sold_on FROM sales_order AS so "
                "INNER JOIN sales_orderitem AS soi ON soi.order_id = so.id AND soi.content_type_id = 19 "
                "INNER JOIN ygag_gifting_gift AS ygg ON soi.object_id = ygg.id  AND ygg.gift_type = 6 AND ygg.state >= 0 "
                "WHERE ygg.gift_type = 6 AND ygg.state >= 0 AND ygg.sold_on BETWEEN '" + str(
            start_date) + " 00:00:00' AND '" + str(end_date) + " 23:59:59' order by so.id desc")
        cur.execute(my_query)
        columns = [column[0] for column in cur.description]
        white_orders = []
        for row in cur.fetchall():
            white_orders.append(dict(zip(columns, row)))

        for w in white_orders:
            white = self.env['white.label.order'].search([('ygg_record_id', '=', w['id'])])
            white.write({'sold_on': w['sold_on']})
            logger.info("WHITE LABEL : %s" % (white))

        # LEGACY ORDER
        my_query = "SELECT cg.purchase_request_id,cg.id,gg.sold_on FROM ygag_corporate_corporategift as cg LEFT JOIN ygag_gifting_gift as gg on gg.id = cg.gift_id WHERE gg.sold_on BETWEEN '" + str(start_date) + " 00:00:00' AND '" + str(end_date) +" 23:59:59'"
        cur.execute(my_query)
        columns = [column[0] for column in cur.description]
        legacy_orders = []
        for row in cur.fetchall():
            legacy_orders.append(dict(zip(columns, row)))

        for w in legacy_orders:
            legacy = self.env['ygg.legacy.order'].search([('ygg_record_id', '=', w['purchase_request_id'])])
            legacy.write({'sold_on': w['sold_on']})
            logger.info("CORPORATE API : %s" % (legacy))

        # GIFT SHOP ORDER

        gift_shop_db = self.env['ygg.config'].search([('db_name', '=', 'ygag_giftshop_db')],
                                                        limit=1)
        con = psycopg2.connect(
            host=gift_shop_db.url,
            user=gift_shop_db.login,
            password=gift_shop_db.password,
            database=gift_shop_db.db_name,
            port=gift_shop_db.port_no
        )

        cur = con.cursor()

        my_query = "SELECT cga.id,cga.sold_on FROM corporates_GeneratedactivationCode as cga WHERE cga.sold_on BETWEEN '" + str(start_date) + " 00:00:00' AND '" + str(end_date) +" 23:59:59'"
        cur.execute(my_query)
        columns = [column[0] for column in cur.description]
        gift_shops = []
        for row in cur.fetchall():
            gift_shops.append(dict(zip(columns, row)))

        for w in gift_shops:
            shop = self.env['gift.shop.order.line'].search([('ygg_record_id', '=', w['id'])])
            shop.write({'sold_on': w['sold_on']})
            logger.info("GIFT SHOP : %s" % (shop))

        my_query = "SELECT cg.id,cg.sold_on FROM corporates_gift as cg WHERE cg.sold_on BETWEEN '" + str(
            start_date) + " 00:00:00' AND '" + str(end_date) + " 23:59:59'"
        cur.execute(my_query)
        columns = [column[0] for column in cur.description]
        gifts = []
        for row in cur.fetchall():
            gifts.append(dict(zip(columns, row)))

        for w in gifts:
            gift = self.env['gift.shop.gifts'].search([('ygg_record_id', '=', w['id'])])
            gift.write({'sold_on': w['sold_on']})
            logger.info("GIFT SHOP GIFT: %s" % (gift))
        logger.info("====UPDATED SOLD/REDEEMED DATES====")

    def cron_fetch_all_dates(self):
        start_date = fields.Date.today()
        end_date = fields.Date.today()

        # REWARDS
        database = self.env['ygg.config'].search([('db_name', '=', 'ygag_rewards_db')], limit=1)
        con = psycopg2.connect(
                host=database.url,
                user=database.login,
                password=database.password,
                database=database.db_name,
                port=database.port_no
            )

        cur = con.cursor()
        my_query = "SELECT gift_id,commission_revenue,redeemed_on FROM corporates_giftreport WHERE redeemed_on BETWEEN '" + str(start_date) + " 00:00:00' AND '" + str(end_date) + " 23:59:59'"
        cur.execute(my_query)
        columns = [column[0] for column in cur.description]
        order_line = []
        for row in cur.fetchall():
            order_line.append(dict(zip(columns, row)))
        commission_amount = 0
        for oline in order_line:
            commission_amount += oline['commission_revenue']['amount_local_currency']
            redeemed_on = oline['redeemed_on']
            cur.execute(
                'SELECT id,fulfilled_on FROM corporates_gift WHERE id = ' + str(int(oline['gift_id'])))
            for k in cur.fetchall():
                order_line = self.env['orders.order.line'].search([('ygg_record_id', '=', oline['gift_id'])])
                order_line.write({'redemption_date': redeemed_on, 'fulfilled_on': k[1]})
                logger.info("Rewards Order Line : %s, %s, %s" % (order_line, redeemed_on, k[1]))

        my_query = "SELECT id,fulfilled_on FROM corporates_gift WHERE fulfilled_on BETWEEN '" + str(start_date) + " 00:00:00' AND '" + str(end_date) + " 23:59:59'"
        cur.execute(my_query)
        columns = [column[0] for column in cur.description]
        order_line = []
        for row in cur.fetchall():
            order_line.append(dict(zip(columns, row)))
        for oline in order_line:
            cur.execute(
                'SELECT commission_revenue,redeemed_on FROM corporates_giftreport WHERE gift_id = ' + str(int(oline['id'])))
            commission_amount = 0
            redeemed_on = False
            for k in cur.fetchall():
                commission_amount += k[0]['amount_local_currency']
                redeemed_on = k[1]
            order_line = self.env['orders.order.line'].search([('ygg_record_id', '=', oline['id'])])
            order_line.write({'redemption_date': redeemed_on, 'fulfilled_on': oline['fulfilled_on']})
            logger.info("Rewards Order Line : %s, %s, %s" % (order_line, redeemed_on, oline['fulfilled_on']))

        # # MY REWARDS
        database = self.env['ygg.config'].search([('db_name', '=', 'ygag_myrewards_db')],
                                                 limit=1)
        con = psycopg2.connect(
            host=database.url,
            user=database.login,
            password=database.password,
            database=database.db_name,
            port=database.port_no
        )

        cur = con.cursor()

        my_query = "SELECT id,fulfilled_on FROM corporates_gift WHERE fulfilled_on BETWEEN '" + str(
            start_date) + " 00:00:00' AND '" + str(end_date) + " 23:59:59'"
        cur.execute(my_query)
        columns = [column[0] for column in cur.description]
        order_line = []
        for row in cur.fetchall():
            order_line.append(dict(zip(columns, row)))
        for oline in order_line:
            order_line = self.env['my.rewards.order.line'].search([('ygg_record_id', '=', oline['id'])])
            order_line.write({'fulfilled_on': oline['fulfilled_on']})
            logger.info("My Rewards Order : %s" % (order_line))

        # #ECOM GIFT
        database = self.env['ygg.config'].search([('db_name', '=', 'ygag_ecom_gifts_db')],limit=1)
        con = psycopg2.connect(
            host=database.url,
            user=database.login,
            password=database.password,
            database=database.db_name,
            port=database.port_no
        )

        cur = con.cursor()

        my_query = ("SELECT gifts_gift.id AS gift_id,sold_on,orders_order.order_id AS order_id FROM gifts_gift "
                    "LEFT JOIN orders_order_item_gifts ON gifts_gift.id = orders_order_item_gifts.gift_id "
                    "LEFT JOIN orders_order_item ON orders_order_item_gifts.orderitem_id = orders_order_item.id "
                    "LEFT JOIN orders_order ON orders_order.id = orders_order_item.order_id WHERE sold_on BETWEEN '" + str(start_date) + " 00:00:00' AND '" + str(end_date) + " 23:59:59'")
        cur.execute(my_query)
        columns = [column[0] for column in cur.description]
        ecom_gifts = []
        for row in cur.fetchall():
            ecom_gifts.append(dict(zip(columns, row)))

        for g in ecom_gifts:
            gift = self.env['ecom.gifts'].search([('ygg_record_id', '=', g['gift_id'])])
            gift.write({'sold_on': g['sold_on'],
                        'order_id': g['order_id']})
            ecom_order = self.env['ecom.orders'].search([('number', '=', g['order_id'])])
            ecom_order.write({'sold_on': g['sold_on']})
            logger.info("ECOM GIFT : %s" % (ecom_order))

        # #WHITE LABEL ORDER
        legacy_database = self.env['ygg.config'].search([('db_name', '=', 'yougotagiftdb_xtradb')],
                                                 limit=1)
        mydb = connector.connect(
            host=legacy_database.url,
            user=legacy_database.login,
            password=legacy_database.password,
            database=legacy_database.db_name)
        cur = mydb.cursor()
        my_query = (
                "SELECT so.id,ygg.sold_on FROM sales_order AS so "
                "INNER JOIN sales_orderitem AS soi ON soi.order_id = so.id AND soi.content_type_id = 19 "
                "INNER JOIN ygag_gifting_gift AS ygg ON soi.object_id = ygg.id  AND ygg.gift_type = 6 AND ygg.state >= 0 "
                "WHERE ygg.gift_type = 6 AND ygg.state >= 0 AND ygg.sold_on BETWEEN '" + str(
            start_date) + " 00:00:00' AND '" + str(end_date) + " 23:59:59' order by so.id desc")
        cur.execute(my_query)
        columns = [column[0] for column in cur.description]
        white_orders = []
        for row in cur.fetchall():
            white_orders.append(dict(zip(columns, row)))

        for w in white_orders:
            white = self.env['white.label.order'].search([('ygg_record_id', '=', w['id'])])
            white.write({'sold_on': w['sold_on']})
            logger.info("WHITE LABEL : %s" % (white))

        # LEGACY ORDER
        my_query = "SELECT cg.purchase_request_id,cg.id,gg.sold_on FROM ygag_corporate_corporategift as cg LEFT JOIN ygag_gifting_gift as gg on gg.id = cg.gift_id WHERE gg.sold_on BETWEEN '" + str(start_date) + " 00:00:00' AND '" + str(end_date) +" 23:59:59'"
        cur.execute(my_query)
        columns = [column[0] for column in cur.description]
        legacy_orders = []
        for row in cur.fetchall():
            legacy_orders.append(dict(zip(columns, row)))

        for w in legacy_orders:
            legacy = self.env['ygg.legacy.order'].search([('ygg_record_id', '=', w['purchase_request_id'])])
            legacy.write({'sold_on': w['sold_on']})
            logger.info("CORPORATE API : %s" % (legacy))

        # GIFT SHOP ORDER

        gift_shop_db = self.env['ygg.config'].search([('db_name', '=', 'ygag_giftshop_db')],
                                                        limit=1)
        con = psycopg2.connect(
            host=gift_shop_db.url,
            user=gift_shop_db.login,
            password=gift_shop_db.password,
            database=gift_shop_db.db_name,
            port=gift_shop_db.port_no
        )

        cur = con.cursor()

        my_query = "SELECT cga.id,cga.sold_on FROM corporates_GeneratedactivationCode as cga WHERE cga.sold_on BETWEEN '" + str(start_date) + " 00:00:00' AND '" + str(end_date) +" 23:59:59'"
        cur.execute(my_query)
        columns = [column[0] for column in cur.description]
        gift_shops = []
        for row in cur.fetchall():
            gift_shops.append(dict(zip(columns, row)))

        for w in gift_shops:
            shop = self.env['gift.shop.order.line'].search([('ygg_record_id', '=', w['id'])])
            shop.write({'sold_on': w['sold_on']})
            logger.info("GIFT SHOP : %s" % (shop))

        my_query = "SELECT cg.id,cg.sold_on FROM corporates_gift as cg WHERE cg.sold_on BETWEEN '" + str(
            start_date) + " 00:00:00' AND '" + str(end_date) + " 23:59:59'"
        cur.execute(my_query)
        columns = [column[0] for column in cur.description]
        gifts = []
        for row in cur.fetchall():
            gifts.append(dict(zip(columns, row)))

        for w in gifts:
            gift = self.env['gift.shop.gifts'].search([('ygg_record_id', '=', w['id'])])
            gift.write({'sold_on': w['sold_on']})
            logger.info("GIFT SHOP GIFT: %s" % (gift))
        logger.info("====UPDATED SOLD/REDEEMED DATES====")

    @api.onchange('payable_tax_id')
    def onchange_payable_tax_id(self):
        self.commission_line_ids.write({'payable_tax_id': self.payable_tax_id.id})

    @api.onchange('vendor_id', 'product_type')
    def onchange_vendor_id(self):
        vendor_products = self.env['product.supplierinfo'].search([('partner_id', '=', self.vendor_id.id),
                                                                   ('product_id.inventory_category', '=', self.product_type)])
        products = vendor_products.mapped('product_id').ids
        all_products = products + self.env['product.product'].search([('retailer_id', '=', self.vendor_id.id)]).ids
        self.product_ids = False
        if self.vendor_id:
            self.product_ids = [(6, 0, all_products)]

    def action_cancel(self):
        self.rewards_ids.write({'comm_calculated': False})
        self.ecom_ids.write({'comm_calculated': False})
        self.group_gift_ids.write({'comm_calculated': False})
        self.gift_shop_line_ids.write({'comm_calculated': False})
        self.legacy_line_ids.write({'comm_calculated': False})
        self.invoice_ids.button_draft()
        self.invoice_ids.button_cancel()
        self.invoice_ids = False
        self.payment_id.action_draft()
        self.write({
            'state': 'cancel',
        })

    def action_reset(self):
        self.write({
            'state': 'draft',
        })

    @api.model
    def create(self, vals):
        if vals.get('name', _('New')) == _('New'):
            vals['name'] = self.env['ir.sequence'].next_by_code(
                'ygg.commission.conf') or False
        res = super(YggCommissionConf, self).create(vals)
        return res

    def view_payment(self):
        if self.payment_id:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Payment',
                'view_mode': 'form',
                'res_id': self.payment_id.id,
                'res_model': 'account.payment',
                'context': "{'create': False}"
            }

    def view_invoice(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Invoice',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.invoice_ids.ids)],
            'res_model': 'account.move',
            'context': "{'create': False}"
        }

    def view_group_gift(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Group Gift Line',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.group_gift_ids.ids)],
            'res_model': 'gift.contribution.line',
            'context': "{'create': False}"
        }

    def view_rewards(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Rewards',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.rewards_ids.ids)],
            'res_model': 'orders.order.line',
            'context': "{'create': False}"
        }

    def view_my_rewards(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'My Rewards',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.my_rewards_ids.ids)],
            'res_model': 'my.rewards.order.line',
            'context': "{'create': False}"
        }

    def view_ecom_order(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'ECOM Order',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.ecom_ids.ids)],
            'res_model': 'ecom.orders.line',
            'context': "{'create': False}"
        }

    def view_legacy_order(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Legacy',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.legacy_line_ids.ids)],
            'res_model': 'legacy.gift.line',
            'context': "{'create': False}"
        }

    def view_gift_shop(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Gift Shop',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.gift_shop_line_ids.ids)],
            'res_model': 'gift.shop.order.line',
            'context': "{'create': False}"
        }

    def action_create_commission_entry(self):
        if not self.commission_line_ids:
            raise UserError(_('No values for creating entries!'))
        if self.vendor_id.comm_revenue_type == 'discount':
            comm_revenue_acc = self.vendor_id.get_currency_account('discount')
            if not comm_revenue_acc:
                raise ValidationError(_('There is no discount account'))
        elif self.vendor_id.comm_revenue_type == 'taxable':
            comm_revenue_acc = self.vendor_id.get_currency_account('taxable')
            if not comm_revenue_acc:
                raise ValidationError(_('There is no taxable account'))
        else:
            comm_revenue_acc = self.vendor_id.get_currency_account('non_taxable')
            if not comm_revenue_acc:
                raise ValidationError(_('There is no Non-taxable account'))
        vals = []
        if self.vendor_id.customer_type == 'pre_paid' and self.vendor_id.api_preset == 'api':
            if not self.vendor_id.adv_account_id:
                raise ValidationError(_('There is no merchant advance account'))
            vals.append((0, 0, {
                'name': 'Advance to suppliers',
                'partner_id': self.vendor_id.id,
                'account_id': self.vendor_id.adv_account_id.id,
                'currency_id': self.base_currency_id.id,
                'credit': 0.0,
                'debit': self.total_commission,
                'amount_currency': self.base_total_commission,
            }))

            vals.append((0, 0, {
                'name': 'Commission Revenue',
                'partner_id': self.vendor_id.id,
                'account_id': comm_revenue_acc,
                'currency_id': self.base_currency_id.id,
                'debit': 0.0,
                'credit': self.total_commission,
                'amount_currency': -1 * self.base_total_commission,
            }))

            journal = self.env.company.comm_journal_id.id

            move1 = self.env['account.move'].create({
                'ref': 'Recognition of realized commission revenue based on actual sales',
                'move_type': 'entry',
                'is_ygg_entry': True,
                'currency_id': self.env.company.currency_id.id,
                'journal_id': journal,
                'comm_conf_id': self.id,
                'date': fields.Date.today(),
                'line_ids': vals,
            })
            self.write({'invoice_ids': [(4, move1.id)]})

            vals = []

            vals.append((0, 0, {
                'name': 'Merchant Payable clearing',
                'partner_id': self.vendor_id.id,
                'account_id': self.vendor_id.get_currency_account('clearing'),
                'currency_id': self.base_currency_id.id,
                'credit': 0.0,
                'debit': self.total_redemption,
                'amount_currency': self.base_total_redemption,
            }))

            vals.append((0, 0, {
                'name': ' Advance to suppliers',
                'partner_id': self.vendor_id.id,
                'account_id': self.vendor_id.adv_account_id.id,
                'currency_id': self.base_currency_id.id,
                'debit': 0.0,
                'credit': self.total_redemption,
                'amount_currency': -1 * self.base_total_redemption,
            }))

            move = self.env['account.move'].create({
                'ref': 'Recognition of cost of sale against advances to supplier at the end of each month',
                'move_type': 'entry',
                'is_ygg_entry': True,
                'currency_id': self.env.company.currency_id.id,
                'journal_id': journal,
                'comm_conf_id': self.id,
                'date': fields.Date.today(),
                'line_ids': vals,
            })
            # move.action_post() #manual posting
            self.write({'invoice_ids': [(4, move.id)]})

        elif self.vendor_id.customer_type in ['pre_paid', 'post_paid'] and self.vendor_id.api_preset == 'preset':
            if not self.env.company.unrealised_comm_acc_id:
                raise ValidationError(_('Missing unrealized commission account!'))
            if not self.env.company.inventory_stock_acc_id:
                raise UserError(
                    _("Inventory Stock account is not set!"))

            vals.append((0, 0, {
                'name': 'Unrealized Commission',
                'partner_id': self.vendor_id.id,
                'account_id': self.env.company.unrealised_comm_acc_id.id,
                'currency_id': self.base_currency_id.id,
                'credit': 0.0,
                'debit': self.total_commission,
                'amount_currency': self.base_total_commission,
            }))

            vals.append((0, 0, {
                'name': 'Commission Revenue',
                'partner_id': self.vendor_id.id,
                'account_id': comm_revenue_acc,
                'currency_id': self.base_currency_id.id,
                'debit': 0.0,
                'credit': self.total_commission,
                'amount_currency': -1 * self.base_total_commission,
            }))

            journal = self.env.company.comm_journal_id.id

            move1 = self.env['account.move'].create({
                'ref': 'Recognition of realized commission revenue at the end of each month',
                'move_type': 'entry',
                'is_ygg_entry': True,
                'currency_id': self.env.company.currency_id.id,
                'journal_id': journal,
                'comm_conf_id': self.id,
                'date': fields.Date.today(),
                'line_ids': vals,
            })

            self.write({'invoice_ids': [(4, move1.id)]})

            vals = []

            vals.append((0, 0, {
                'name': 'Merchant Payable clearing',
                'partner_id': self.vendor_id.id,
                'account_id': self.vendor_id.get_currency_account('clearing'),
                'currency_id': self.base_currency_id.id,
                'credit': 0.0,
                'debit': self.total_redemption,
                'amount_currency': self.base_total_redemption,
            }))

            vals.append((0, 0, {
                'name': 'Inventory stocks',
                'partner_id': self.vendor_id.id,
                'account_id': self.env.company.inventory_stock_acc_id.id,
                'currency_id': self.base_currency_id.id,
                'debit': 0.0,
                'credit': self.total_redemption,
                'amount_currency': -1 * self.base_total_redemption,
            }))

            move = self.env['account.move'].create({
                'ref': 'Recognition of cost of sale of inventory stock at the end of each month',
                'move_type': 'entry',
                'is_ygg_entry': True,
                'currency_id': self.env.company.currency_id.id,
                'journal_id': journal,
                'comm_conf_id': self.id,
                'date': fields.Date.today(),
                'line_ids': vals,
            })
            # move.action_post() #manual posting
            self.write({'invoice_ids': [(4, move.id)]})
        else:
            if self.merchant_type == 'post_paid':
                vals.append((0, 0, {
                    'name': 'Payable Clearing',
                    'partner_id': self.vendor_id.id,
                    'account_id': self.vendor_id.get_currency_account('clearing'),
                    'currency_id': self.base_currency_id.id,
                    'credit': 0.0,
                    'debit': self.total_redemption,
                    'amount_currency': self.base_total_redemption,
                }))

                vals.append((0, 0, {
                    'name': 'Commission',
                    'partner_id': self.vendor_id.id,
                    'account_id': comm_revenue_acc,
                    'currency_id': self.base_currency_id.id,
                    'debit': 0.0,
                    'credit': self.total_commission,
                    'amount_currency': -1 * self.base_total_commission,
                }))

                for line in self.commission_line_ids:
                    if line.payable_tax_id:
                        com_vat_amount = line.commission_amount * line.payable_tax_id.amount / 100
                        base_vat_amount = line.commission_amount * line.payable_tax_id.amount / 100
                        if line.currency_id != self.env.company.currency_id:
                            commission = line.currency_id._convert(
                                    line.commission_amount, self.env.company.currency_id, self.env.company,
                                    date.today())

                            com_vat_amount = commission * line.payable_tax_id.amount / 100

                        if line.currency_id != self.base_currency_id:
                            commission = line.currency_id._convert(
                                    line.commission_amount, self.base_currency_id, self.env.company,
                                    date.today())

                            base_vat_amount = commission * line.payable_tax_id.amount / 100
                        vat_account = line.payable_tax_id.invoice_repartition_line_ids.mapped('account_id')[
                            0].id if line.payable_tax_id else False

                        vals.append((0, 0, {
                            'name': line.brand_id.name,
                            'partner_id': self.vendor_id.id,
                            'account_id': vat_account,
                            'currency_id': self.base_currency_id.id,
                            'debit': 0.0,
                            'credit': com_vat_amount,
                            'amount_currency': -1 * base_vat_amount,
                        }))

                val = self.base_total_redemption - (self.base_total_commission + self.base_total_vat_payable)

                vals.append((0, 0, {
                    'name': 'Account Payable',
                    'partner_id': self.vendor_id.id,
                    'account_id': self.vendor_id.get_currency_account('payable'),
                    'currency_id': self.base_currency_id.id,
                    'credit': self.total_redemption - (self.total_commission + self.total_vat_payable),
                    'debit': 0.0,
                    'amount_currency': -1 * val,
                }))

                journal = self.env.company.comm_journal_id.id

                move = self.env['account.move'].create({
                    'ref': 'Commission Entry',
                    'move_type': 'entry',
                    'is_ygg_entry': True,
                    'currency_id': self.env.company.currency_id.id,
                    'journal_id': journal,
                    'comm_conf_id': self.id,
                    'is_intercompany': True,
                    'date': fields.Date.today(),
                    'line_ids': vals,
                })
                # move.action_post() #manual posting
                self.write({'invoice_ids': [(4, move.id)]})

        self.rewards_ids.write({'comm_calculated': True})
        self.ecom_ids.write({'comm_calculated': True})
        self.group_gift_ids.write({'comm_calculated': True})
        self.gift_shop_line_ids.write({'comm_calculated': True})
        self.legacy_line_ids.write({'comm_calculated': True})
        self.write({
            'state': 'posted',
        })

    def action_create_payment(self):
        if self.base_total_commission or self.base_total_redemption or self.base_total_vat_payable:
            if not self.journal_id:
                raise UserError(_('Select Bank for payment !'))
            if self.payment_id:
                self.payment_id.write({
                    'date': fields.Date.today(),
                    'amount': self.base_total_redemption - (self.base_total_commission + self.base_total_vat_payable),
                    'payment_type': 'outbound',
                    'partner_type': 'supplier',
                    'journal_id': self.journal_id.id,
                    'partner_id': self.vendor_id.id,
                    'currency_id': self.base_currency_id.id,
                    'payment_method_id': self.env.ref('account.account_payment_method_manual_in').id,
                })
                # self.payment_id.action_post() #manual posting
            else:
                payment_vals = {
                    'date': fields.Date.today(),
                    'amount': self.base_total_redemption - (self.base_total_commission + self.base_total_vat_payable),
                    'payment_type': 'outbound',
                    'partner_type': 'supplier',
                    'journal_id': self.journal_id.id,
                    'partner_id': self.vendor_id.id,
                    'currency_id': self.base_currency_id.id,
                    'payment_method_id': self.env.ref('account.account_payment_method_manual_in').id,
                }
                payment_id = self.env['account.payment'].create(payment_vals)
                self.payment_id = payment_id.id
        self.write({
            'state': 'paid',
        })

    def action_create_invoice(self):
        for rec in self:
            invoice_lines = []
            for line in rec.commission_line_ids:
                vals = {
                    'name': line.brand_id.name,
                    'price_unit': line.commission_amount,
                    'quantity': 1,
                    'product_id': line.brand_id.id,
                }
                invoice_lines.append((0, 0, vals))

            if invoice_lines:
                invoice_id = self.env['account.move'].create({
                    'move_type': 'out_invoice',
                    'is_ygg_entry': True,
                    'partner_id': rec.vendor_id.id,
                    'currency_id': rec.currency_id.id,
                    'invoice_line_ids': invoice_lines
                })
                rec.invoice_ids |= invoice_id
                rec.state = 'invoiced'

    @api.depends('commission_line_ids', 'commission_line_ids.payable_tax_id')
    def _compute_payable(self):
        for rec in self:
            rec.total_payable = rec.total_redemption - (rec.total_commission + rec.total_vat_payable)
            rec.base_total_payable = rec.base_total_redemption - (rec.base_total_commission + rec.base_total_vat_payable)

    @api.depends('commission_line_ids', 'commission_line_ids.payable_tax_id')
    def _compute_totals(self):
        for rec in self:
            vat_base_amount = 0
            for line in rec.commission_line_ids:
                if line.payable_tax_id.amount:
                    commission_amount_in_base = line.currency_id._convert(
                        line.commission_amount, self.env.company.currency_id, self.env.company, date.today())
                    vat_base_amount += commission_amount_in_base * line.payable_tax_id.amount / 100
            base_currency_lines = rec.commission_line_ids.filtered(lambda x: x.currency_id.id == self.env.company.currency_id.id)
            foreign_currency_lines = rec.commission_line_ids.filtered(lambda x: x.currency_id.id != self.env.company.currency_id.id)
            foreign_currencies = foreign_currency_lines.mapped('currency_id')
            foreign_comm = 0
            foreign_redem = 0
            for c in list(set(foreign_currencies)):
                cur_lines = foreign_currency_lines.filtered(lambda x: x.currency_id.id == c.id)
                commission_amount_in_base = c._convert(
                    sum(cur_lines.mapped('commission_amount')), self.env.company.currency_id, self.env.company, date.today())
                foreign_comm += commission_amount_in_base
                price_unit_in_base = c._convert(
                    sum(cur_lines.mapped('unit_price')), self.env.company.currency_id, self.env.company,
                    date.today())
                foreign_redem += price_unit_in_base

            total_commission = sum(base_currency_lines.mapped('commission_amount')) + foreign_comm
            total_redemption = sum(base_currency_lines.mapped('unit_price')) + foreign_redem

            rec.total_commission = total_commission
            rec.total_redemption = total_redemption
            rec.total_vat_payable = vat_base_amount

            rec.base_total_commission = self.env.company.currency_id._convert(
                        total_commission, self.base_currency_id, self.env.company, date.today())
            rec.base_total_redemption = self.env.company.currency_id._convert(
                        total_redemption, self.base_currency_id, self.env.company, date.today())
            rec.base_total_vat_payable = self.env.company.currency_id._convert(
                        vat_base_amount, self.base_currency_id, self.env.company, date.today())

    def _compute_sale_orders(self):
        for rec in self:
            orders = self.env['ygg.orders.order'].sudo().search(
                [('created_on', '>=', rec.start_date), ('created_on', '<=', rec.end_date)])
            rec.ygg_orders_order = [(6, 0, orders.ids)]

    def compute_commission_line(self):
        for rec in self:
            # convert date to datetime and convert to utc
            local_timezone = self.env.user.tz
            start_date_utc_naive = convert_to_utc(rec.start_date, local_timezone)
            end_date_utc_naive = convert_to_utc(rec.end_date, local_timezone, min=False)

            rec.gift_shop_line_ids = False
            rec.group_gift_ids = False
            rec.rewards_ids = False
            rec.my_rewards_ids = False
            rec.ecom_ids = False
            rec.legacy_line_ids = False

            # Rewards Commission
            if rec.product_type == "redemption":
                order_lines = (
                    self.env["orders.order.line"]
                    .sudo()
                    .search(
                        [
                            ("order_id", "!=", False),
                            ("comm_calculated", "=", False),
                            ("product_id", "in", rec.product_ids.ids),
                            ("retailer_id", "=", rec.vendor_id.id),
                            ("redemption_date", ">=", start_date_utc_naive),
                            ("redemption_date", "<=", end_date_utc_naive),
                        ]
                    )
                )
            else:
                order_lines = (
                    self.env["orders.order.line"]
                    .sudo()
                    .search(
                        [
                            ("order_id", "!=", False),
                            ("order_id.state", "=", "entry_posted"),
                            ("comm_calculated", "=", False),
                            ("product_id", "in", rec.product_ids.ids),
                            ("retailer_id", "=", rec.vendor_id.id),
                            ("fulfilled_on", ">=", start_date_utc_naive),
                            ("fulfilled_on", "<=", end_date_utc_naive),
                        ]
                    )
                )

            products = list(set(order_lines.mapped("product_id")))
            vals = []
            rewardids = []
            for p in products:
                prod_line = order_lines.filtered(
                    lambda x: x.product_id.id == p.id and not x.ecom_gifts_ids
                )
                gift_lines = order_lines.filtered(
                    lambda x: x.product_id.id == p.id and x.ecom_gifts_ids
                )
                base_currency_lines = prod_line.filtered(
                    lambda x: x.order_id.currency_id.id
                    == self.env.company.currency_id.id
                )
                foreign_currency_lines = prod_line.filtered(
                    lambda x: x.order_id.currency_id.id
                    != self.env.company.currency_id.id
                )

                base_currency_gift_lines = gift_lines.filtered(
                    lambda x: x.order_id.currency_id.id
                    == self.env.company.currency_id.id
                )
                foreign_currency_gift_lines = gift_lines.filtered(
                    lambda x: x.order_id.currency_id.id
                    != self.env.company.currency_id.id
                )

                rewardids += prod_line.ids
                rewardids += gift_lines.ids
                if foreign_currency_lines:
                    foreign_currencies = foreign_currency_lines.mapped(
                        "order_id.currency_id"
                    )
                    for c in list(set(foreign_currencies)):
                        cur_lines = foreign_currency_lines.filtered(
                            lambda x: x.order_id.currency_id.id == c.id
                        )
                        sum_unit_price = sum(cur_lines.mapped("sub_total"))
                        sum_commission_amount = sum(
                            cur_lines.mapped("commission_amount")
                        )
                        val = (
                            0,
                            0,
                            {
                                "brand_id": p.id,
                                "database": "rewards",
                                "product_qty": sum(prod_line.mapped("product_qty")),
                                "unit_price": sum_unit_price,
                                "commission_amount": sum_commission_amount,
                                "payable_tax_id": rec.payable_tax_id.id,
                                "currency_id": c.id,
                            },
                        )
                        vals.append(val)

                if base_currency_lines:
                    val = (
                        0,
                        0,
                        {
                            "brand_id": p.id,
                            "database": "rewards",
                            "product_qty": sum(prod_line.mapped("product_qty")),
                            "unit_price": sum(base_currency_lines.mapped("sub_total")),
                            "commission_amount": sum(
                                base_currency_lines.mapped("commission_amount")
                            ),
                            "payable_tax_id": rec.payable_tax_id.id,
                            "currency_id": self.env.company.currency_id.id,
                        },
                    )
                    vals.append(val)

                if foreign_currency_gift_lines:
                    gift_products = foreign_currency_gift_lines.mapped(
                        "ecom_gifts_ids"
                    ).mapped("product_id")
                    for prod in list(set(gift_products)):
                        gift_pro_lines = foreign_currency_gift_lines.mapped(
                            "ecom_gifts_ids"
                        ).filtered(lambda x: x.product_id.id == prod.id)
                        foreign_currencies = gift_pro_lines.mapped(
                            "order_id.currency_id"
                        )
                        for c in list(set(foreign_currencies)):
                            cur_lines = gift_pro_lines.filtered(
                                lambda x: x.order_id.currency_id.id == c.id
                            )
                            sum_unit_price = sum(cur_lines.mapped("sub_total"))
                            sum_commission_amount = sum(
                                cur_lines.mapped("commission_amount")
                            )
                            val = (
                                0,
                                0,
                                {
                                    "brand_id": prod.id,
                                    "database": "rewards",
                                    "product_qty": len(cur_lines),
                                    "unit_price": sum_unit_price,
                                    "commission_amount": sum_commission_amount,
                                    "payable_tax_id": rec.payable_tax_id.id,
                                    "currency_id": c.id,
                                },
                            )
                            vals.append(val)

                if base_currency_gift_lines:
                    gift_products = base_currency_gift_lines.mapped(
                        "ecom_gifts_ids"
                    ).mapped("product_id")
                    for prod in list(set(gift_products)):
                        gift_pro_lines = base_currency_gift_lines.mapped(
                            "ecom_gifts_ids"
                        ).filtered(lambda x: x.product_id.id == prod.id)
                        val = (
                            0,
                            0,
                            {
                                "brand_id": prod.id,
                                "database": "rewards",
                                "product_qty": len(gift_pro_lines),
                                "unit_price": sum(gift_pro_lines.mapped("amount")),
                                "commission_amount": sum(
                                    gift_pro_lines.mapped("commission_amount")
                                ),
                                "payable_tax_id": rec.payable_tax_id.id,
                                "currency_id": self.env.company.currency_id.id,
                            },
                        )
                        vals.append(val)

            rec.write({"rewards_ids": [(6, 0, rewardids)]})

            # My Rewards Commission
            if rec.product_type == "redemption":
                order_lines = (
                    self.env["my.rewards.order.line"]
                    .sudo()
                    .search(
                        [
                            ("order_id", "!=", False),
                            ("comm_calculated", "=", False),
                            ("product_id", "in", rec.product_ids.ids),
                            ("retailer_id", "=", rec.vendor_id.id),
                            ("redemption_date", ">=", start_date_utc_naive),
                            ("redemption_date", "<=", end_date_utc_naive),
                        ]
                    )
                )
            else:
                order_lines = (
                    self.env["my.rewards.order.line"]
                    .sudo()
                    .search(
                        [
                            ("order_id", "!=", False),
                            ("order_id.state", "=", "invoice"),
                            ("comm_calculated", "=", False),
                            ("product_id", "in", rec.product_ids.ids),
                            ("retailer_id", "=", rec.vendor_id.id),
                            ("fulfilled_on", ">=", start_date_utc_naive),
                            ("fulfilled_on", "<=", end_date_utc_naive),
                        ]
                    )
                )

            products = list(set(order_lines.mapped("product_id")))
            my_rewardids = []
            for p in products:
                prod_line = order_lines.filtered(
                    lambda x: x.product_id.id == p.id and not x.ecom_gifts_ids
                )
                gift_lines = order_lines.filtered(
                    lambda x: x.product_id.id == p.id and x.ecom_gifts_ids
                )
                base_currency_lines = prod_line.filtered(
                    lambda x: x.order_id.currency_id.id
                    == self.env.company.currency_id.id
                )
                foreign_currency_lines = prod_line.filtered(
                    lambda x: x.order_id.currency_id.id
                    != self.env.company.currency_id.id
                )

                base_currency_gift_lines = gift_lines.filtered(
                    lambda x: x.order_id.currency_id.id
                    == self.env.company.currency_id.id
                )
                foreign_currency_gift_lines = gift_lines.filtered(
                    lambda x: x.order_id.currency_id.id
                    != self.env.company.currency_id.id
                )

                my_rewardids += prod_line.ids
                my_rewardids += gift_lines.ids
                if foreign_currency_lines:
                    foreign_currencies = foreign_currency_lines.mapped(
                        "order_id.currency_id"
                    )
                    for c in list(set(foreign_currencies)):
                        cur_lines = foreign_currency_lines.filtered(
                            lambda x: x.order_id.currency_id.id == c.id
                        )
                        sum_unit_price = sum(cur_lines.mapped("sub_total"))
                        sum_commission_amount = sum(
                            cur_lines.mapped("commission_amount")
                        )
                        val = (
                            0,
                            0,
                            {
                                "brand_id": p.id,
                                "database": "my_rewards",
                                "product_qty": sum(prod_line.mapped("product_qty")),
                                "unit_price": sum_unit_price,
                                "commission_amount": sum_commission_amount,
                                "payable_tax_id": rec.payable_tax_id.id,
                                "currency_id": c.id,
                            },
                        )
                        vals.append(val)

                if base_currency_lines:
                    val = (
                        0,
                        0,
                        {
                            "brand_id": p.id,
                            "database": "my_rewards",
                            "product_qty": sum(prod_line.mapped("product_qty")),
                            "unit_price": sum(base_currency_lines.mapped("sub_total")),
                            "commission_amount": sum(
                                base_currency_lines.mapped("commission_amount")
                            ),
                            "payable_tax_id": rec.payable_tax_id.id,
                            "currency_id": self.env.company.currency_id.id,
                        },
                    )
                    vals.append(val)

                if foreign_currency_gift_lines:
                    gift_products = foreign_currency_gift_lines.mapped(
                        "ecom_gifts_ids"
                    ).mapped("product_id")
                    for prod in list(set(gift_products)):
                        gift_pro_lines = foreign_currency_gift_lines.mapped(
                            "ecom_gifts_ids"
                        ).filtered(lambda x: x.product_id.id == prod.id)
                        foreign_currencies = gift_pro_lines.mapped("currency_id")
                        for c in list(set(foreign_currencies)):
                            cur_lines = gift_pro_lines.filtered(
                                lambda x: x.currency_id.id == c.id
                            )
                            sum_unit_price = sum(cur_lines.mapped("amount"))
                            sum_commission_amount = sum(
                                cur_lines.mapped("commission_amount")
                            )
                            val = (
                                0,
                                0,
                                {
                                    "brand_id": prod.id,
                                    "database": "my_rewards",
                                    "product_qty": len(cur_lines),
                                    "unit_price": sum_unit_price,
                                    "commission_amount": sum_commission_amount,
                                    "payable_tax_id": rec.payable_tax_id.id,
                                    "currency_id": c.id,
                                },
                            )
                            vals.append(val)

                if base_currency_gift_lines:
                    gift_products = base_currency_gift_lines.mapped(
                        "ecom_gifts_ids"
                    ).mapped("product_id")
                    for prod in list(set(gift_products)):
                        gift_pro_lines = base_currency_gift_lines.mapped(
                            "ecom_gifts_ids"
                        ).filtered(lambda x: x.product_id.id == prod.id)
                        val = (
                            0,
                            0,
                            {
                                "brand_id": prod.id,
                                "database": "my_rewards",
                                "product_qty": len(gift_pro_lines),
                                "unit_price": sum(gift_pro_lines.mapped("amount")),
                                "commission_amount": sum(
                                    gift_pro_lines.mapped("commission_amount")
                                ),
                                "payable_tax_id": rec.payable_tax_id.id,
                                "currency_id": self.env.company.currency_id.id,
                            },
                        )
                        vals.append(val)

            rec.write({"my_rewards_ids": [(6, 0, my_rewardids)]})

            # ECOM Order Commission
            ecom_order_lines = (
                self.env["ecom.orders.line"]
                .sudo()
                .search(
                    [
                        ("ecom_order_id", "!=", False),
                        ("comm_calculated", "=", False),
                        ("product_id", "in", rec.product_ids.ids),
                        ("ecom_order_id.order_status", "in", ["accounted", "paid"]),
                    ]
                )
            )

            products = list(set(ecom_order_lines.mapped("product_id")))
            ecomids = []
            for p in products:
                prod_lines = ecom_order_lines.filtered(
                    lambda x: x.product_id.id == p.id
                    and not x.ecom_gifts_ids
                    and x.ecom_order_id.sold_on
                    and x.ecom_order_id.sold_on >= start_date_utc_naive
                    and x.ecom_order_id.sold_on <= end_date_utc_naive
                )
                gift_lines = ecom_order_lines.filtered(
                    lambda x: x.product_id.id == p.id and x.ecom_gifts_ids
                )
                giftlines = []
                for l in gift_lines:
                    for g in l.ecom_gifts_ids:
                        if (
                            g.sold_on
                            and g.sold_on >= start_date_utc_naive
                            and g.sold_on <= end_date_utc_naive
                        ):
                            giftlines.append(l.id)
                gift_lines = self.env["ecom.orders.line"].browse(giftlines)

                base_currency_gift_lines = gift_lines.filtered(
                    lambda x: x.currency_id.id == self.env.company.currency_id.id
                )
                foreign_currency_gift_lines = gift_lines.filtered(
                    lambda x: x.currency_id.id != self.env.company.currency_id.id
                )
                ecomids += giftlines

                if foreign_currency_gift_lines:
                    gift_products = foreign_currency_gift_lines.mapped(
                        "ecom_gifts_ids"
                    ).mapped("product_id")
                    for prod in list(set(gift_products)):
                        gift_pro_lines = foreign_currency_gift_lines.mapped(
                            "ecom_gifts_ids"
                        ).filtered(lambda x: x.product_id.id == prod.id)
                        foreign_currencies = gift_pro_lines.mapped("currency_id")
                        for c in list(set(foreign_currencies)):
                            cur_lines = gift_pro_lines.filtered(
                                lambda x: x.currency_id.id == c.id
                            )
                            sum_unit_price = sum(cur_lines.mapped("amount"))
                            sum_commission_amount = sum(
                                cur_lines.mapped("commission_amount")
                            )
                            val = (
                                0,
                                0,
                                {
                                    "brand_id": prod.id,
                                    "database": "ecom",
                                    "product_qty": len(cur_lines),
                                    "unit_price": sum_unit_price,
                                    "commission_amount": sum_commission_amount,
                                    "payable_tax_id": rec.payable_tax_id.id,
                                    "currency_id": c.id,
                                },
                            )
                            vals.append(val)

                if base_currency_gift_lines:
                    gift_products = base_currency_gift_lines.mapped(
                        "ecom_gifts_ids"
                    ).mapped("product_id")
                    for prod in list(set(gift_products)):
                        gift_pro_lines = base_currency_gift_lines.mapped(
                            "ecom_gifts_ids"
                        ).filtered(lambda x: x.product_id.id == prod.id)
                        val = (
                            0,
                            0,
                            {
                                "brand_id": prod.id,
                                "database": "ecom",
                                "product_qty": len(gift_pro_lines),
                                "unit_price": sum(gift_pro_lines.mapped("amount")),
                                "commission_amount": sum(
                                    gift_pro_lines.mapped("commission_amount")
                                ),
                                "payable_tax_id": rec.payable_tax_id.id,
                                "currency_id": self.env.company.currency_id.id,
                            },
                        )
                        vals.append(val)

                base_currency_prod_lines = prod_lines.filtered(
                    lambda x: x.currency_id.id == self.env.company.currency_id.id
                )
                foreign_currency_prod_lines = prod_lines.filtered(
                    lambda x: x.currency_id.id != self.env.company.currency_id.id
                )
                ecomids += prod_lines.ids

                if foreign_currency_prod_lines:
                    line_products = foreign_currency_prod_lines.mapped("product_id")
                    for prod in list(set(line_products)):
                        pro_lines = foreign_currency_prod_lines.filtered(
                            lambda x: x.product_id.id == prod.id
                        )
                        foreign_currencies = pro_lines.mapped("currency_id")
                        for c in list(set(foreign_currencies)):
                            cur_lines = pro_lines.filtered(
                                lambda x: x.currency_id.id == c.id
                            )
                            sum_unit_price = sum(
                                cur_lines.mapped("line_price_incl_tax")
                            )
                            sum_commission_amount = 0
                            val = (
                                0,
                                0,
                                {
                                    "brand_id": prod.id,
                                    "database": "ecom",
                                    "product_qty": len(cur_lines),
                                    "unit_price": sum_unit_price,
                                    "commission_amount": sum_commission_amount,
                                    "payable_tax_id": rec.payable_tax_id.id,
                                    "currency_id": c.id,
                                },
                            )
                            vals.append(val)

                if base_currency_prod_lines:
                    line_products = base_currency_prod_lines.mapped("product_id")
                    for prod in list(set(line_products)):
                        pro_lines = base_currency_prod_lines.filtered(
                            lambda x: x.product_id.id == prod.id
                        )
                        val = (
                            0,
                            0,
                            {
                                "brand_id": prod.id,
                                "database": "ecom",
                                "product_qty": len(pro_lines),
                                "unit_price": sum(
                                    pro_lines.mapped("line_price_incl_tax")
                                ),
                                "commission_amount": 0,
                                "payable_tax_id": rec.payable_tax_id.id,
                                "currency_id": self.env.company.currency_id.id,
                            },
                        )
                        vals.append(val)

            rec.write({"ecom_ids": [(6, 0, ecomids)]})

            # Legacy Order
            legacy_lines = (
                self.env["legacy.gift.line"]
                .sudo()
                .search(
                    [
                        ("order_id", "!=", False),
                        ("retailer_id", "=", rec.vendor_id.id),
                        ("product_id", "in", rec.product_ids.ids),
                        ("sold_on", ">=", start_date_utc_naive),
                        ("sold_on", "<=", end_date_utc_naive),
                        ("comm_calculated", "=", False),
                    ]
                )
            ).filtered(
                lambda x: x.order_id.move_ids.filtered(lambda x: x.state == "posted")
            )
            if legacy_lines:
                products = list(set(legacy_lines.mapped("product_id")))
                legacy_line_ids = []
                for p in products:
                    prod_line = legacy_lines.filtered(
                        lambda x: x.product_id.id == p.id and not x.comm_calculated
                    )
                    base_currency_lines = prod_line.filtered(
                        lambda x: x.currency_id.id == self.env.company.currency_id.id
                    )
                    foreign_currency_lines = prod_line.filtered(
                        lambda x: x.currency_id.id != self.env.company.currency_id.id
                    )
                    legacy_line_ids.extend(prod_line.ids)

                    if base_currency_lines:
                        val = (
                            0,
                            0,
                            {
                                "brand_id": p.id,
                                "database": "legacy",
                                "product_qty": len(prod_line),
                                "unit_price": sum(
                                    prod_line.mapped("amount_in_currency")
                                ),
                                "commission_amount": sum(
                                    prod_line.mapped("commission_value")
                                ),
                                "payable_tax_id": rec.payable_tax_id.id,
                                "currency_id": self.env.company.currency_id.id,
                            },
                        )
                        vals.append(val)

                    if foreign_currency_lines:
                        foreign_currencies = foreign_currency_lines.mapped(
                            "currency_id"
                        )
                        for c in list(set(foreign_currencies)):
                            cur_lines = foreign_currency_lines.filtered(
                                lambda x: x.currency_id.id == c.id
                            )
                            sum_unit_price = sum(cur_lines.mapped("amount_in_currency"))
                            sum_commission_amount = sum(
                                cur_lines.mapped("commission_value")
                            )
                            val = (
                                0,
                                0,
                                {
                                    "brand_id": p.id,
                                    "database": "legacy",
                                    "product_qty": len(cur_lines),
                                    "unit_price": sum_unit_price,
                                    "commission_amount": sum_commission_amount,
                                    "payable_tax_id": rec.payable_tax_id.id,
                                    "currency_id": c.id,
                                },
                            )
                            vals.append(val)
                rec.write({"legacy_line_ids": [(6, 0, legacy_line_ids)]})

            # Group Gift Commission
            orders = (
                self.env["group.gift.orders"]
                .sudo()
                .search(
                    [
                        ("order_line", "!=", False),
                        ("brand_id", "in", rec.product_ids.ids),
                        ("created_on", ">=", start_date_utc_naive),
                        ("created_on", "<=", end_date_utc_naive),
                    ]
                )
            )
            if orders:
                products = list(set(orders.order_line.mapped("brand_id")))
                gg_ids = []
                for p in products:
                    prod_line = orders.order_line.filtered(
                        lambda x: x.brand_id.id == p.id
                        and x.state == "entry_posted"
                        and not x.comm_calculated
                    )
                    base_currency_lines = prod_line.filtered(
                        lambda x: x.contribution_line_id.currency_id.id
                        == self.env.company.currency_id.id
                    )
                    foreign_currency_lines = prod_line.filtered(
                        lambda x: x.contribution_line_id.currency_id.id
                        != self.env.company.currency_id.id
                    )
                    gg_ids.extend(prod_line.ids)

                    if base_currency_lines:
                        val = (
                            0,
                            0,
                            {
                                "brand_id": p.id,
                                "database": "group_gift",
                                "product_qty": len(prod_line),
                                "unit_price": sum(prod_line.mapped("amount")),
                                "commission_amount": sum(
                                    prod_line.mapped("commission_amount")
                                ),
                                "payable_tax_id": rec.payable_tax_id.id,
                                "currency_id": self.env.company.currency_id.id,
                            },
                        )
                        vals.append(val)

                    if foreign_currency_lines:
                        foreign_currencies = foreign_currency_lines.mapped(
                            "contribution_line_id.currency_id"
                        )
                        for c in list(set(foreign_currencies)):
                            cur_lines = foreign_currency_lines.filtered(
                                lambda x: x.contribution_line_id.currency_id.id == c.id
                            )
                            sum_unit_price = sum(cur_lines.mapped("amount"))
                            sum_commission_amount = sum(
                                cur_lines.mapped("commission_amount")
                            )
                            val = (
                                0,
                                0,
                                {
                                    "brand_id": p.id,
                                    "database": "group_gift",
                                    "product_qty": len(cur_lines),
                                    "unit_price": sum_unit_price,
                                    "commission_amount": sum_commission_amount,
                                    "payable_tax_id": rec.payable_tax_id.id,
                                    "currency_id": c.id,
                                },
                            )
                            vals.append(val)
                rec.write({"group_gift_ids": [(6, 0, gg_ids)]})

            # Gift Shop Commission
            gift_shop_lines = (
                self.env["gift.shop.order.line"]
                .sudo()
                .search(
                    [
                        ("brand_id", "in", rec.product_ids.ids),
                        ("comm_calculated", "=", False),
                        ("code_order_id.state", "=", "entry_posted"),
                    ]
                )
            )
            if gift_shop_lines:
                products = list(set(gift_shop_lines.mapped("brand_id")))
                shop_ids = []
                for p in products:
                    prod_lines = gift_shop_lines.filtered(
                        lambda x: x.brand_id.id == p.id
                        and not x.shop_gift_ids
                        and x.sold_on
                        and x.sold_on >= start_date_utc_naive
                        and x.sold_on <= end_date_utc_naive
                    )
                    gift_lines = gift_shop_lines.filtered(
                        lambda x: x.brand_id.id == p.id and x.shop_gift_ids
                    )
                    giftlines = []
                    for l in gift_lines:
                        for g in l.shop_gift_ids:
                            if (
                                g.sold_on
                                and g.sold_on >= start_date_utc_naive
                                and g.sold_on <= end_date_utc_naive
                            ):
                                giftlines.append(l.id)
                    gift_lines = self.env["gift.shop.order.line"].browse(giftlines)

                    base_currency_gift_lines = gift_lines.filtered(
                        lambda x: x.currency_id.id == self.env.company.currency_id.id
                    )
                    foreign_currency_gift_lines = gift_lines.filtered(
                        lambda x: x.currency_id.id != self.env.company.currency_id.id
                    )
                    shop_ids += giftlines

                    if foreign_currency_gift_lines:
                        gift_products = foreign_currency_gift_lines.mapped(
                            "shop_gift_ids"
                        ).mapped("brand_id")
                        for prod in list(set(gift_products)):
                            gift_pro_lines = foreign_currency_gift_lines.mapped(
                                "shop_gift_ids"
                            ).filtered(lambda x: x.brand_id.id == prod.id)
                            foreign_currencies = gift_pro_lines.mapped("currency_id")
                            for c in list(set(foreign_currencies)):
                                cur_lines = gift_pro_lines.filtered(
                                    lambda x: x.currency_id.id == c.id
                                )
                                sum_unit_price = sum(cur_lines.mapped("amount"))
                                sum_commission_amount = sum(
                                    cur_lines.mapped("commission_value")
                                )
                                val = (
                                    0,
                                    0,
                                    {
                                        "brand_id": prod.id,
                                        "database": "gift_shop",
                                        "product_qty": len(cur_lines),
                                        "unit_price": sum_unit_price,
                                        "commission_amount": sum_commission_amount,
                                        "payable_tax_id": rec.payable_tax_id.id,
                                        "currency_id": c.id,
                                    },
                                )
                                vals.append(val)

                    if base_currency_gift_lines:
                        gift_products = base_currency_gift_lines.mapped(
                            "shop_gift_ids"
                        ).mapped("brand_id")
                        for prod in list(set(gift_products)):
                            gift_pro_lines = base_currency_gift_lines.mapped(
                                "shop_gift_ids"
                            ).filtered(lambda x: x.brand_id.id == prod.id)
                            val = (
                                0,
                                0,
                                {
                                    "brand_id": prod.id,
                                    "database": "gift_shop",
                                    "product_qty": len(gift_pro_lines),
                                    "unit_price": sum(gift_pro_lines.mapped("amount")),
                                    "commission_amount": sum(
                                        gift_pro_lines.mapped("commission_value")
                                    ),
                                    "payable_tax_id": rec.payable_tax_id.id,
                                    "currency_id": self.env.company.currency_id.id,
                                },
                            )
                            vals.append(val)

                    base_currency_prod_lines = prod_lines.filtered(
                        lambda x: x.currency_id.id == self.env.company.currency_id.id
                    )
                    foreign_currency_prod_lines = prod_lines.filtered(
                        lambda x: x.currency_id.id != self.env.company.currency_id.id
                    )
                    shop_ids += prod_lines.ids

                    if foreign_currency_prod_lines:
                        line_products = foreign_currency_prod_lines.mapped("brand_id")
                        for prod in list(set(line_products)):
                            pro_lines = foreign_currency_prod_lines.filtered(
                                lambda x: x.brand_id.id == prod.id
                            )
                            foreign_currencies = pro_lines.mapped("currency_id")
                            for c in list(set(foreign_currencies)):
                                cur_lines = pro_lines.filtered(
                                    lambda x: x.currency_id.id == c.id
                                )
                                sum_unit_price = sum(cur_lines.mapped("amount"))
                                sum_commission_amount = sum(
                                    cur_lines.mapped("commission_value")
                                )

                                val = (
                                    0,
                                    0,
                                    {
                                        "brand_id": prod.id,
                                        "database": "gift_shop",
                                        "product_qty": len(cur_lines),
                                        "unit_price": sum_unit_price,
                                        "commission_amount": sum_commission_amount,
                                        "payable_tax_id": rec.payable_tax_id.id,
                                        "currency_id": c.id,
                                    },
                                )
                                vals.append(val)

                    if base_currency_prod_lines:
                        line_products = base_currency_prod_lines.mapped("brand_id")
                        for prod in list(set(line_products)):
                            pro_lines = base_currency_prod_lines.filtered(
                                lambda x: x.brand_id.id == prod.id
                            )
                            val = (
                                0,
                                0,
                                {
                                    "brand_id": prod.id,
                                    "database": "ecom",
                                    "product_qty": len(pro_lines),
                                    "unit_price": sum(pro_lines.mapped("amount")),
                                    "commission_amount": sum(
                                        pro_lines.mapped("commission_value")
                                    ),
                                    "payable_tax_id": rec.payable_tax_id.id,
                                    "currency_id": self.env.company.currency_id.id,
                                },
                            )
                            vals.append(val)

                rec.write({"gift_shop_line_ids": [(6, 0, shop_ids)]})

            rec.commission_line_ids.unlink()
            rec.commission_line_ids = vals
            rec.redemption_line_ids.unlink()
            rec.redemption_line_ids = vals


class YggCommissionLine(models.Model):
    _name = 'ygg.commission.line'

    commission_conf_id = fields.Many2one('ygg.commission.conf')
    brand_id = fields.Many2one('product.product')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)
    commission_amount = fields.Monetary('Commission Amount')
    commission_per = fields.Float('Commission %')
    product_qty = fields.Float('Product Qty')
    unit_price = fields.Monetary('Unit Price')
    sub_total = fields.Monetary('Sub Total', compute="compute_subtotal")
    database = fields.Selection([('legacy', 'Legacy'), ('rewards', 'Rewards'), ('my_rewards', 'My Rewards'), ('group_gift', 'Group Gift'), ('gift_shop', 'Gift Shop'), ('ecom', 'ECOM')], default='rewards')
    categ_id = fields.Many2one('ygg.corporate.category', string="Corporate Category")
    tax_id = fields.Many2one(related='commission_conf_id.payable_tax_id')
    payable_tax_id = fields.Many2one('account.tax', string='Payable Tax', domain="[('id', '=', tax_id)]")

    @api.depends('product_qty', 'unit_price')
    @api.onchange('product_qty', 'unit_price')
    def compute_subtotal(self):
        for rec in self:
             rec.sub_total = rec.product_qty * rec.unit_price


class YggRedemptionLine(models.Model):
    _name = 'ygg.redemption.line'

    commission_conf_id = fields.Many2one('ygg.commission.conf')
    brand_id = fields.Many2one('product.product')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)
    commission_amount = fields.Float('Commission Amount')
    product_qty = fields.Float('Product Qty')
    unit_price = fields.Monetary('Unit Price')
    sub_total = fields.Monetary('Sub Total')
    database = fields.Selection([('legacy', 'Legacy'), ('rewards', 'Rewards'), ('my_rewards', 'My Rewards'), ('group_gift', 'Group Gift'), ('gift_shop', 'Gift Shop'), ('ecom', 'ECOM')], default='rewards')
    categ_id = fields.Many2one('ygg.corporate.category', string="Corporate Category")
    tax_id = fields.Many2one(related='commission_conf_id.payable_tax_id')
    payable_tax_id = fields.Many2one('account.tax', string='Payable Tax', domain="[('id', '=', tax_id)]")
