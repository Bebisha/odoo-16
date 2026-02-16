COUNTRY_QUERY = "SELECT name, country_id FROM catalogue_store WHERE id = %s"
ORDER_ITEM_QUERY = """
SELECT
    ol.line_price_before_discounts_incl_tax,
    ol.line_price_before_discounts_excl_tax,
    pat.id AS pat_id,
    pat.code AS pat_code,
    pat.name AS pat_name,
    cs.name AS con_name,
    cs.country_id AS con_code,
    cp.id AS prod_id,
    cp.upc AS prod_code,
    cp.retailer_id,
    pp.id AS ret_id,
    pp.name AS ret_name,
    pp.code AS ret_code,
    cp.title AS prod_name,
    cp.store_id,
    ol.id,
    ol.order_id,
    ol.partner_name,
    ol.partner_id,
    ol.quantity,
    ol.line_price_incl_tax,
    ol.line_price_excl_tax,
    ol.line_price_before_discounts_incl_tax,
    ol.line_price_before_discounts_excl_tax,
    ol.unit_price_incl_tax,
    ol.unit_price_excl_tax,
    ol.status,
    ol.partner_id,
    ol.product_id,
    ol.created_on,
    ol.line_reference,
    ol.modified_on,
    ol.order_id AS line_order_id
FROM
    order_line AS ol
    INNER JOIN catalogue_product AS cp ON cp.id = ol.product_id
    INNER JOIN partner_partner AS pp ON pp.id = cp.retailer_id
    INNER JOIN catalogue_store AS cs ON cs.id = cp.store_id
    INNER JOIN partner_partner AS pat ON pat.id = ol.partner_id
WHERE
    ol.order_id = %s
"""

ORDER_LINE_MAPPING = [
    "id",
    "line_id",
    "delivery_method",
    "conversion_rate",
    "reporting_currency",
    "price_in_cart_currency",
    "payment_gateway_charge",
    "tax_rate_in_cart_currency",
    "price_in_reporting_currency",
    "extra_charge_in_cart_currency",
    "conversion_rate_cart_currency",
    "extra_charge_in_cart_currency",
    "denomination_in_cart_currency",
    "price_in_denomination_currency",
    "tax_rate_in_reporting_currency",
    "tax_rate_in_denomination_currency",
    "extra_charge_in_reporting_currency",
    "denomination_in_reporting_currency",
    "extra_charge_in_reporting_currency",
    "denomination_in_denomination_currency",
    "extra_charge_in_denomination_currency",
    "extra_charge_in_denomination_currency",
    "price_in_denomination_currency_before_pay",
    "tax_rate_in_denomination_currency_before_pay",
    "extra_charge_in_denomination_currency_before_pay",
]
ORDER_LINE_QUERY = "SELECT %s FROM order_orderlinequantitydetail WHERE line_id = %s"

PAYMENT_DETAIL_MAPPING = [
    "id",
    "order_id",
    "currency",
    "paid_amount",
    "payment_status",
    "payment_method",
    "payment_gateway",
    "processing_fee",
    "settlement_entity",
]
PAYMENT_DETAIL_QUERY = "SELECT %s FROM payment_paymentdetail WHERE order_id = %s"

TRANSACTION_SELECTION = [
    "id",
    "amount",
    "service_fee",
    "currency",
    "base_amount",
    "vat_amount",
    "customer_email",
    "payment_gateway",
    "customer_name",
    "paid_amount",
    "payment_status",
    "payment_reference",
    "order_reference",
    "payment_method",
    "transaction_id",
    "redeemed_amount",
    "payable_amount"
]

GATEWAY_TRANSACTION_QUERY = """
SELECT
    %s
FROM
    youpayclient_youpayclienttransactiondata
WHERE
    payment_status in ('paid', 'refunded', 'chargeback')
    and transaction_id = '%s'
"""
ORDER_ID_PREFIX = "ECMGFT_%s"
