odoo.define('kg_limit_products_website.cart_limit_alert', function (require) {
    "use strict";

    const ajax = require('web.ajax');

    /**
     * ✅ Product Page (+) button
     */
    $(document).on('click', '.js_add_cart_json[aria-label="Add one"]', function (ev) {
        ev.preventDefault();
        ev.stopImmediatePropagation();   // 🚀 prevent Odoo’s default from firing

        let $btn = $(this);
        let $form = $btn.closest('form');
        let product_id = $form.find('input[name="product_id"]').val();
        let $qty_input = $form.find('input[name="add_qty"]');
        let current_qty = parseInt($qty_input.val()) || 0;
        let new_qty = current_qty + 1;

        ajax.jsonRpc('/shop/product/get_limit', 'call', {
            product_id: product_id,
        }).then(function (result) {
            if (result && result.limit > 0) {
                if (new_qty + result.already_purchased > result.limit) {
                    alert(`⚠️ You already purchased ${result.already_purchased}.
You cannot buy more than ${result.limit} units of this product.`);
                    $qty_input.val(Math.max(result.remaining, 0)); // reset to remaining allowed
                } else {
                    $qty_input.val(new_qty); // safe → update qty field
                }
            } else {
                $qty_input.val(new_qty); // fallback if no limit
            }
        });
    });



    $('body').on('click', '.js_cart_summary a[href*="/shop/checkout"]', function(ev) {
        ev.preventDefault();
//        ev.stopImmediatePropagation();

        const $btn = $(this);
        console.log("🚀 Proceed to Checkout clicked");

        // gather all products in cart
        let items = [];
$('#cart_products .js_quantity').each(function() {
 let $input = $(this);
    let product_id = $input.data('product-id'); // fetch product ID
    let qty = parseInt($input.val()) || 0;
    console.log("📦 Product:", product_id, "Qty:", qty);

            if (product_id && qty > 0) {
                items.push({ product_id: product_id, qty: qty });
                console.log('items',items)
            }
        });
//$('#cart_products .js_quantity').each(function() {
//    let $input = $(this);
//    let product_id = $input.data('product-id'); // fetch product ID
//    let qty = parseInt($input.val()) || 0;
//    console.log("📦 Product:", product_id, "Qty:", qty);
//});

        console.log("🛒 Items to check limits:", items);

        if (!items.length) {
            console.log("⚠️ Cart empty, redirecting to checkout anyway");
            window.location.href = $btn.attr('href'); // fallback if cart empty
            return;
        }

        // check limits via backend
        ajax.jsonRpc('/shop/cart/check_limits', 'call', { items: items }).then(function(result) {
            console.log("🔎 Backend check result:", result);

            if (result && result.message) {
                console.warn("⚠️ Limit warning:", result.message);
                alert(result.message); // show error
            } else {
                console.log("✅ All limits OK, proceeding to checkout");
                window.location.href = $btn.attr('href'); // proceed to checkout
            }
        }).catch(function(err) {
            console.error("❌ Ajax error while checking limits:", err);
            window.location.href = $btn.attr('href'); // fallback
        });
    });

$(document).on('click', '.btn.btn-primary.float-end[href*="/shop/checkout"]', function(ev) {
    ev.preventDefault();
    ev.stopImmediatePropagation();

    const $btn = $(this);
    console.log("🚀 Proceed to Checkout clicked (new button)");

    // Gather all products in cart
    let items = [];
    $('#cart_products .js_quantity').each(function() {
        let $input = $(this);
        let product_id = $input.data('product-id');
        let qty = parseInt($input.val()) || 0;

        if (product_id && qty > 0) {
            items.push({ product_id: product_id, qty: qty });
        }
    });

    console.log("🛒 Items to check limits:", items);

    if (!items.length) {
        console.log("⚠️ Cart empty, redirecting anyway");
        window.location.href = $btn.attr('href');
        return;
    }

    // Check limits via backend
    ajax.jsonRpc('/shop/cart/check_limits', 'call', { items: items }).then(function(result) {
        console.log("🔎 Backend check result:", result);

        if (result && result.message) {
            console.warn("⚠️ Limit warning:", result.message);
            alert(result.message); // show error
        } else {
            console.log("✅ All limits OK, proceeding to checkout");
            window.location.href = $btn.attr('href');
        }
    }).catch(function(err) {
        console.error("❌ Ajax error:", err);
        window.location.href = $btn.attr('href');
    });
});

});
