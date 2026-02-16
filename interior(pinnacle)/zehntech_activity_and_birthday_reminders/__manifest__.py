{
    'name': "All-in-One Activity & Birthday Reminders",
    'description': """ The All-in-One Activity and Birthday Reminder module provides a comprehensive solution for managing both task deadlines and employee birthdays within your organization. It combines the functionality of activity deadline reminders, CRM task notifications, and employee birthday alerts, offering a seamless experience for staying on top of important dates.
                       This module automatically sends email reminders for upcoming activity deadlines and task due dates, ensuring that users never miss critical tasks. Additionally, it keeps track of employee birthdays and sends automated birthday wishes, while providing users with an overview of upcoming birthdays. 
                       By integrating activity management and employee birthday notifications into one module, it streamlines communication, boosts task management efficiency, and fosters a positive work culture through timely celebrations. """,
    'version': "16.0.1.0.0",
    'summary': "Streamline your workflow and foster a positive work environment with this powerful All-in-One Activity & Birthday Reminders Odoo app. Effortlessly track activity deadlines, receive timely task reminders, and celebrate employee birthdays with automated greetings, all within a single, user-friendly interface.",
    "category": "Email - Discuss",
    "author": "Zehntech Technologies Inc.",
    "company": "Zehntech Technologies Inc.",
    "maintainer": "Zehntech Technologies Inc.",
    "contributor": "Zehntech Technologies Inc.",
    "website": "https://www.zehntech.com/",
    "support": "odoo-support@zehntech.com", 
    'depends': ['mail','project', 'crm', 'hr'],
    'data': [
        # 'views/activity_mail_views.xml',
        'views/hr_department_views.xml',
        'views/res_config_settings_views.xml',
        'views/hr_employee_views.xml',
        'data/email_templates.xml',
        'data/ir_cron_data.xml',
    ],

    'i18n': [
            'i18n/es.po',#spanish translation file
            'i18n/fr.po',#french translation file
            'i18n/de.po',#german translation file
            'i18n/ja_JP.po',#japanese translation file
    ],
    
    "images": ['static/description/banner.png'],
    "license": "OPL-1",
    "installable": True,
    "application": True,
    "auto_install": False,
    "price": 00.00,
    "currency": "USD",
}