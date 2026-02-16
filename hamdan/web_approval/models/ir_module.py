from odoo import models

class IrModuleModule(models.Model):
    _inherit = 'ir.module.module'

    def button_uninstall(self):
        for module in self:
            ir_models = module.downstream_dependencies()
            ir_models_xids = ir_models._get_external_ids()
            module_names = set(ir_models().mapped('name'))

            def lost(model):
                xids = ir_models_xids.get(model.id, ())
                return xids and all(xid.split('.')[0] in module_names for xid in xids)

            # find the models that have all their XIDs in the given modules
            model_ids = ir_models.filtered(lost).sorted('name')
        dsdss
        return super(IrModuleModule, self).button_uninstall()
