CORPORATE_USER_QUERY = """
    SELECT corporate.id, corporate.corporate_code 
      FROM ygag_corporate_corporateuser as corporate_user
INNER JOIN ygag_corporate_corporate AS corporate 
        ON corporate.id = corporate_user.corporate_id
     WHERE corporate_user.id = %s
"""
CURRENCY_QUERY = "SELECT id, code from sales_currency WHERE id = %s"

