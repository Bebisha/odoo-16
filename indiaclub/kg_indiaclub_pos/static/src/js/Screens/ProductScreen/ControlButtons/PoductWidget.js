/** @odoo-module **/

import ProductsWidget from "point_of_sale.ProductsWidget";
import Registries from "point_of_sale.Registries";

const KGStockProductsWidget = (ProductsWidget) =>
    class KGStockProductsWidget extends ProductsWidget {
        get subcategories() {
            const categoryIds = this.env.pos.db.get_category_childs_ids(this.selectedCategoryId);
            const subcategories = categoryIds.map(id => this.env.pos.db.get_category_by_id(id));

            const pricelist = this.currentOrder ? this.currentOrder.default_pricelist : this.env.pos.default_pricelist;

            const allowedCategoryIds = (pricelist?.items || [])
                .filter(item => item.pos_category_id)
                .map(item => item.pos_category_id[0])
                .filter((id, index, self) => id && self.indexOf(id) === index);
            const filteredSubcategories = subcategories.filter(cat => allowedCategoryIds.includes(cat.id));
            return filteredSubcategories;
        }

        get breadcrumbs() {
            if (this.selectedCategoryId === this.env.pos.db.root_category_id) return [];

            const categoryPath = [
                ...this.env.pos.db
                    .get_category_ancestors_ids(this.selectedCategoryId)
                    .slice(1),
                this.selectedCategoryId,
            ];

            const pricelist = this.currentOrder ? this.currentOrder.pricelist : this.env.pos.pricelist;
            const allowedCategoryIds = (pricelist?.items || [])
                .filter(item => item.pos_category_id)
                .map(item => item.pos_category_id[0])
                .filter((id, index, self) => id && self.indexOf(id) === index);

            const filteredBreadcrumbs = categoryPath
                .map(id => this.env.pos.db.get_category_by_id(id))
                .filter(cat => allowedCategoryIds.includes(cat.id));
            return filteredBreadcrumbs;
        }
    };

Registries.Component.extend(ProductsWidget, KGStockProductsWidget);
