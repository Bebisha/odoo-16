from ..core.utils import get_row_from_result


class GiftColumn:
    """
    Spend log entry types.
    """

    ROOT = "root_id"
    PARENT = "parent_id"
    CHILD = "child_id"


def create_spend_entry(config, column, results, gift):
    for row in get_row_from_result(results):
        pk, root_id, parent_id, child_id, spend_on = row
        log_entry = (
            config.env["ecom.spend.log.entry"]
            .sudo()
            .search([("ygg_record_id", "=", pk)])
        )
        parent_gift = config.env["ecom.gifts"].sudo().search(  # NOSONAR
            [("ygg_record_id", "=", parent_id)], limit=1)
        child_gift = config.env["ecom.gifts"].sudo().search(
            [("ygg_record_id", "=", child_id)], limit=1)
        root_gift = config.env["ecom.gifts"].sudo().search(
            [("ygg_record_id", "=", root_id)], limit=1)
        if child_gift:
            spend_on = spend_on.replace(tzinfo=None) if spend_on else False
            child_gift.write({
                "spend_on": spend_on,
                "legacy_parent_gift_id": parent_gift.legacy_gift_id,
            })
        spend_log_data = {
            "ygg_record_id": pk,
            "child_id": child_gift.id,
            "parent_id": parent_gift.id,
            "root_id": root_gift.id,
            "db_name": config.db_name,
        }
        if log_entry:
            log_entry.write(spend_log_data)
        else:
            config.env["ecom.spend.log.entry"].sudo().create(spend_log_data)
