# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import models, http
from odoo.http import request
from odoo.addons.kg_mobile_api.common import (_convert_image_to_base64)


class IrHttp(models.AbstractModel):
    _inherit = 'ir.http'

    def session_info(self):
        result = super(IrHttp, self).session_info()
        user = http.request.env.user
        is_portal_user = user.has_group('base.group_portal')
        if is_portal_user:
            dependent_list = []
            if user.partner_id.child_ids:
                for i in user.partner_id.child_ids:
                    if i.free_member:
                        dependent_list.append({
                            'name': str(i.name if i.name else '' + ' ' + i.surname if i.surname else ''),
                            'dependent_type': i.dependent_type,
                            'age': user.partner_id.age
                        })

            # Image data
            base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
            binary_url = str(base_url) + '/web/image?model=res.partner&id=' + str(
                user.partner_id.id) + '&field=image_1920'

            model = 'res.partner'
            record_id = user.partner_id.id
            binary_field = 'image_medium'
            base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
            image_url = f"{base_url}/web/image?model={model}&id={record_id}&field={binary_field}"

            binary_data = _convert_image_to_base64(user.partner_id.image_1920)
            result['member_name'] = user.partner_id.member_name
            result['membership_no'] = user.partner_id.membership_no
            result['email'] = user.partner_id.email
            result['member_category'] = user.partner_id.membership_type_id.name
            result['member_category_id'] = user.partner_id.membership_type_id.id
            result['dependent_detailes'] = dependent_list
            result['phone'] = user.partner_id.phone
            result['whatsapp_no'] = user.partner_id.whatsapp_no if user.partner_id.whatsapp_no else ''
            result['address'] = user.partner_id.contact_address
            result['age'] = user.partner_id.age
            result['image'] = user.partner_id.start_image_url
            result['banner_image1'] = user.company_id.banner_image_url1
            result['banner_image2'] = user.company_id.banner_image_url2
            result['banner_image3'] = user.company_id.banner_image_url3
            result['banner_image4'] = user.company_id.banner_image_url4
            result['binary_image'] = binary_data
            result['membership_validity'] = user.partner_id.membership_validity
        return result

    @classmethod
    def _auth_method_user(cls):
        session_id = request.httprequest.cookies.get('session_id')
        if session_id:
            return True
        if request.env.uid is None:
            raise http.SessionExpiredException("Session expired")
