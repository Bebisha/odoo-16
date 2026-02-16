TYPE = "single"
CURRENCY_QUERY = "SELECT id, iso_code FROM currencies_currency WHERE id = %s"
CORPORATE_QUERY = """
    SELECT corporate.id AS corporate_id, corporate.code AS corporate_code 
    FROM corporates_corporateuser AS corporate_user 
    INNER JOIN corporates_corporate AS corporate 
    ON corporate.id = corporate_user.corporate_id 
    WHERE corporate_user.id = %s
"""
COUNTRY_QUERY = "SELECT id, iso_code FROM countries_country WHERE id = %s"
