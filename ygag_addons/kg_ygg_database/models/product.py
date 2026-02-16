from odoo import api, fields, models


class ProductProduct(models.Model):
    _inherit = "product.product"

    db_name = fields.Char("Database name")
    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
    created_on = fields.Datetime("Date Added")
    retailer_id = fields.Many2one(
        "res.partner", string="Retailer", domain="[('supplier_rank', '>', 0)]"
    )
    is_generic = fields.Boolean("Is Generic", default=False)
    is_brand = fields.Boolean("Brand Product", default=False)
    is_topup = fields.Boolean("Is Topup Product", default=False)
    product_code = fields.Char("Code", default=False)
    region_id = fields.Many2one("ygg.corporate.region", string="Region")
    sales_type = fields.Selection(
        [("normal", "Normal"), ("white", "White Label")],
        string="Sales Type",
        default="normal",
    )
    detailed_type = fields.Selection(
        [
            ("consu", "Consumable"),
            ("service", "Service"),
            ("product", "Storable Product"),
        ],
        string="Product Type",
        default="product",
        required=True,
        help="A storable product is a product for which you manage stock. The Inventory app has to be installed.\n"
        "A consumable product is a product for which stock is not managed.\n"
        "A service is a non-material product you provide.",
    )
    inventory_category = fields.Selection(
        related="retailer_id.inventory_category", string="Inventory Category"
    )
    core_product_id = fields.Many2one("core.products", string="Core Product")

    corp_discount_lines = fields.One2many("ygg.brand.discount", "brand_id")
    ygg_currency_id = fields.Many2one("res.currency", string="Currency")

    _sql_constraints = [
        (
            "product_code_brand_uniq",
            "unique (product_code)",
            "The code of the Brand must be unique !",
        )
    ]

    def name_get(self):
        result = super(ProductProduct, self).name_get()
        res = []
        for rec in self:
            if rec.product_code:
                res.append((rec.id, "[" + rec.product_code + "] " + rec.name))
            else:
                res.append((rec.id, rec.name))
        return res or result

    @api.model
    def _name_search(
        self, name="", args=None, operator="ilike", limit=100, name_get_uid=None
    ):
        domain = ["|", ("name", operator, name), ("product_code", operator, name)]
        if args:
            args += domain
        else:
            args = domain
        product_ids = self._search(args, limit=limit, access_rights_uid=name_get_uid)
        return product_ids
