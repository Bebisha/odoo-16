def bulk_update_query(*, objs, pk, table_name, fields):
    """Generate bulk update single query.

    This function will generate bulk update query using CASE statements.
    Note: Run this function only in batch wise order otherwise, the function will
    generate a large SQL query. The purpose of this query is to reduce the maximum
    number of I/O.
    """
    sql_parts = ["UPDATE {} SET".format(table_name)]
    for field in fields:
        case_parts = ["{} = CASE".format(field)]
        for obj in objs:
            pk_value = str(obj[pk])
            field_value = str(obj[field])
            part = "WHEN {} = '{}' THEN '{}'".format(pk, pk_value, field_value)
            case_parts.append(part)
        case_parts.append("ELSE {}".format(field))
        case_parts.append("END,")
        sql_parts.append("\n".join(case_parts))
    sql_parts[-1] = sql_parts[-1].rstrip(",")
    pks = [str(obj[pk]) for obj in objs]
    sql_parts.append("WHERE {} IN ({});".format(pk, ", ".join(pks)))
    return "\n".join(sql_parts)
