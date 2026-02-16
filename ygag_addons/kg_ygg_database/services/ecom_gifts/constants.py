CURRENCY_QUERY = "SELECT id, code FROM core_currency WHERE id = %s"
CORE_PRODUCT_QUERY = "SELECT name, code, created_on FROM core_product WHERE id = %s"
PRODUCT_QUERY = "SELECT name, code, is_generic FROM brands_brand WHERE id = %s"
COMMISSION_QUERY = """
    SELECT
        gift_id, commission_revenue, commission_rate
    FROM
        ecom_reports_giftderivate
    WHERE
        gift_id IN {}
"""
LINE_QUERY = """
SELECT
    orders_order_item.reference_id AS line_reference,
    gifts_gift.id AS gift_id,
    sold_on,
    meta_data.order_id AS order_id
FROM
    gifts_gift
    LEFT JOIN orders_order_item_gifts
    ON gifts_gift.id = orders_order_item_gifts.gift_id
    LEFT JOIN orders_order_item
    ON orders_order_item_gifts.orderitem_id = orders_order_item.id
    LEFT JOIN gifts_gift_meta_data as meta_data
    ON gifts_gift.id = meta_data.gift_id
WHERE
    gifts_gift.id = %s
"""
SPEND_LOG_QUERY = """
    SELECT id, root_id, parent_id, child_id, created_on
    FROM gifts_spendlogentry WHERE %s = %s
"""
GIFT_QUERY = """
SELECT
    gifts_gift.id,
    gifts_gift.brand_id,
    gifts_gift.currency_id,
    gifts_gift.product_id,
    gifts_gift.amount,
    gifts_gift.amount_in_aed,
    gifts_gift.code,
    gifts_gift.expiry_date,
    gifts_gift.is_offer_applied,
    gifts_gift.legacy_gift_id,
    gifts_gift.state,
    gifts_gift.created_on,
    gifts_gift.sold_on,
    gifts_gift.redeemed_date,
    orders_order_item.reference_id AS line_reference,
    gifts_gift.id AS gift_id,
    meta_data.order_id AS order_id,
    gifts_gift.settlement_entity,
    gifts_gift.applied_offer_amount,
    gifts_gift.applied_offer_amount_in_aed
FROM
    gifts_gift
    LEFT JOIN orders_order_item_gifts
    ON gifts_gift.id = orders_order_item_gifts.gift_id
    LEFT JOIN orders_order_item
    ON orders_order_item_gifts.orderitem_id = orders_order_item.id
    LEFT JOIN gifts_gift_meta_data as meta_data
    ON gifts_gift.id = meta_data.gift_id
WHERE
    gifts_gift.id = %s;
"""
