from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    jsonify,
)
from flask_login import login_required, current_user
from ..models import Order, OrderItem, MenuItem, Reservation
from ..extensions import db

bp = Blueprint("order", __name__, url_prefix="/order")
DELIVERY_FEE = 50


def _build_cart_items(cart_data):
    items = []
    subtotal = 0
    cleaned_cart = {}

    for raw_item_id, raw_quantity in cart_data.items():
        try:
            item_id = int(raw_item_id)
            quantity = int(raw_quantity)
        except (TypeError, ValueError):
            continue

        if quantity <= 0:
            continue

        item = MenuItem.query.get(item_id)
        if not item or not item.is_available:
            continue

        item_total = item.price * quantity
        items.append({"item": item, "quantity": quantity, "subtotal": item_total})
        subtotal += item_total
        cleaned_cart[str(item.id)] = quantity

    return items, subtotal, cleaned_cart


def _sync_cart_session(cleaned_cart):
    if cleaned_cart:
        session["cart"] = cleaned_cart
    else:
        session.pop("cart", None)


@bp.route("/cart")
def cart():
    items, subtotal, cleaned_cart = _build_cart_items(session.get("cart", {}))
    _sync_cart_session(cleaned_cart)

    return render_template(
        "user/cart.html",
        items=items,
        subtotal=subtotal,
        delivery_fee=DELIVERY_FEE if items else 0,
        grand_total=subtotal + (DELIVERY_FEE if items else 0),
    )


@bp.route("/add-to-cart", methods=["POST"])
def add_to_cart():
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    def _json_or_redirect(error_message, status_code=400):
        if is_ajax:
            return jsonify({"success": False, "error": error_message}), status_code
        flash(error_message, "error")
        return redirect(url_for("menu.index"))

    try:
        item_id = int(request.form.get("item_id", ""))
        quantity = int(request.form.get("quantity", 1))
    except (TypeError, ValueError):
        return _json_or_redirect("Invalid item or quantity.")

    if quantity <= 0:
        return _json_or_redirect("Quantity must be at least 1.")

    item = MenuItem.query.get(item_id)
    if not item or not item.is_available:
        return _json_or_redirect("This menu item is no longer available.", 404)

    cart = session.get("cart", {})
    item_key = str(item_id)
    cart[item_key] = int(cart.get(item_key, 0)) + quantity
    session["cart"] = cart

    cart_count = 0
    for value in cart.values():
        try:
            cart_count += int(value)
        except (TypeError, ValueError):
            continue

    if is_ajax:
        return jsonify(
            {
                "success": True,
                "message": "Item added to cart!",
                "item_name": item.name,
                "cart_count": cart_count,
                "cart_url": url_for("order.cart"),
            }
        )

    flash("Item added to cart!", "success")
    return redirect(url_for("order.cart"))


@bp.route("/update-cart", methods=["POST"])
def update_cart():
    item_id = request.form.get("item_id")

    try:
        quantity = int(request.form.get("quantity", 0))
    except (TypeError, ValueError):
        flash("Invalid quantity.", "error")
        return redirect(url_for("order.cart"))

    cart = session.get("cart", {})
    if quantity > 0:
        cart[item_id] = quantity
    else:
        cart.pop(item_id, None)
    session["cart"] = cart
    return redirect(url_for("order.cart"))


@bp.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    cart = session.get("cart", {})
    items, subtotal, cleaned_cart = _build_cart_items(cart)
    _sync_cart_session(cleaned_cart)

    if not items:
        flash("Cart is empty", "error")
        return redirect(url_for("menu.index"))

    if request.method == "POST":
        order_total = subtotal + DELIVERY_FEE
        order = Order(
            user_id=current_user.id,
            total=0,
            phone=request.form.get("phone"),
            address=request.form.get("address"),
            notes=request.form.get("notes"),
        )
        db.session.add(order)
        db.session.flush()

        for entry in items:
            item = entry["item"]
            quantity = entry["quantity"]
            order_item = OrderItem(
                order_id=order.id,
                menu_item_id=item.id,
                item_name=item.name,
                quantity=quantity,
                price=item.price,
            )
            db.session.add(order_item)

        order.total = order_total
        db.session.commit()
        session.pop("cart", None)
        flash("Order placed successfully!", "success")
        return redirect(url_for("order.my_orders"))

    return render_template(
        "user/checkout.html",
        items=items,
        subtotal=subtotal,
        delivery_fee=DELIVERY_FEE,
        grand_total=subtotal + DELIVERY_FEE,
    )


@bp.route("/my-orders")
@login_required
def my_orders():
    orders = (
        Order.query.filter_by(user_id=current_user.id)
        .order_by(Order.created_at.desc())
        .all()
    )
    return render_template("user/orders.html", orders=orders)


@bp.route("/cancel/<int:order_id>")
@login_required
def cancel_order(order_id):
    order = Order.query.filter_by(id=order_id, user_id=current_user.id).first_or_404()
    if order.status != "pending":
        flash("Only pending orders can be cancelled", "error")
        return redirect(url_for("order.my_orders"))
    order.status = "cancelled"
    db.session.commit()
    flash("Order cancelled!", "success")
    return redirect(url_for("order.my_orders"))


@bp.route("/reorder/<int:order_id>")
@login_required
def reorder(order_id):
    original_order = Order.query.filter_by(
        id=order_id, user_id=current_user.id
    ).first_or_404()
    cart = session.get("cart", {})
    for item in original_order.items:
        if item.menu_item_id:
            cart[str(item.menu_item_id)] = (
                cart.get(str(item.menu_item_id), 0) + item.quantity
            )
    session["cart"] = cart
    flash("Items added to cart!", "success")
    return redirect(url_for("order.cart"))


@bp.route("/dashboard")
@login_required
def user_dashboard():
    from datetime import datetime

    today = datetime.now().date()

    user_orders = (
        Order.query.filter_by(user_id=current_user.id)
        .order_by(Order.created_at.desc())
        .limit(5)
        .all()
    )

    user_reservations = (
        Reservation.query.filter_by(user_id=current_user.id)
        .order_by(Reservation.date.desc())
        .limit(5)
        .all()
    )

    total_orders = Order.query.filter_by(user_id=current_user.id).count()
    pending_orders = Order.query.filter_by(
        user_id=current_user.id, status="pending"
    ).count()
    completed_orders = Order.query.filter_by(
        user_id=current_user.id, status="completed"
    ).count()
    total_spent = (
        db.session.query(db.func.sum(Order.total))
        .filter_by(user_id=current_user.id)
        .scalar()
        or 0
    )

    upcoming_reservations = (
        Reservation.query.filter(
            Reservation.user_id == current_user.id,
            Reservation.date >= today,
            Reservation.status != "cancelled",
        )
        .order_by(Reservation.date.asc())
        .limit(3)
        .all()
    )

    return render_template(
        "user/dashboard.html",
        orders=user_orders,
        reservations=user_reservations,
        total_orders=total_orders,
        pending_orders=pending_orders,
        completed_orders=completed_orders,
        total_spent=total_spent,
        upcoming_reservations=upcoming_reservations,
    )
