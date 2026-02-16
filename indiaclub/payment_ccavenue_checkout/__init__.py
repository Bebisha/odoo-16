# -*- coding: utf-8 -*-
#################################################################################
#
#   Copyright (c) 2015-Present Webkul Software Pvt. Ltd. (<https://webkul.com/>)
#   See LICENSE file for full copyright and licensing details.
#################################################################################

from . import models
from . import controllers

from odoo.addons.payment import setup_provider, reset_payment_provider


from logging import getLogger
_logger = getLogger(__name__)

def pre_init_check(cr):
    from odoo import release
    from odoo.exceptions import Warning
    server_series = release.series  
    _logger.info(f'****************server series {server_series}*************')
    if server_series != '16.0':
        raise Warning(
            'Module support Odoo series 16.0 found {}'.format(server_series))
    return True

def post_init_hook(cr, registry):
    setup_provider(cr, registry, 'ccavenue_checkout')


def uninstall_hook(cr, registry):
    reset_payment_provider(cr, registry, 'ccavenue_checkout')
