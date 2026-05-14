from datetime import datetime

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import current_user
from ..models import MenuItem, Category, Order, OrderItem, Reservation, Review, Table, User
from ..extensions import db
from ..utils.images import (
    is_remote_image_value,
    resolve_menu_image_storage_path,
    save_uploaded_menu_image,
)
from ..services.admin_service import (
    get_dashboard_stats,
    get_status_breakdown,
    get_top_items,
    get_category_performance,
    get_sales_by_day,
)

bp = Blueprint("admin", __name__, url_prefix="/admin")

STATUS_META = {
    "pending": ("Pending", "badge-warning"),
    "confirmed": ("Confirmed", "badge-success"),
    "completed": ("Completed", "badge-success"),
    "cancelled": ("Cancelled", "badge-error"),
}


def _resolve_admin_menu_image(image_value, item_name):
    normalized = (image_value or "").strip()
    if normalized and is_remote_image_value(normalized):
        raise ValueError(
            "External image URLs are disabled. Use a local image filename/path or upload an image."
        )
    resolved_image = resolve_menu_image_storage_path(normalized, item_name)
    if normalized and not resolved_image:
        raise ValueError(
            "Local image not found. Use a file from frontend/static/images or upload one."
        )
    return resolved_image


@bp.before_request
def require_admin():
    if not current_user.is_authenticated or not current_user.is_admin:
        if request.path.endswith("/live") or request.path.startswith("/admin/api/"):
            return jsonify({"error": "Unauthorized"}), 401
        flash("Access denied", "error")
        return redirect(url_for("menu.index"))


@bp.route("/")
def dashboard():
    stats = get_dashboard_stats()
    status_breakdown = get_status_breakdown(stats["total_orders"])
    top_items = get_top_items()
    category_performance = get_category_performance()
    sales_by_day = get_sales_by_day()

    return render_template(
        "admin/dashboard.html",
        **stats,
        status_breakdown=status_breakdown,
        top_items=top_items,
        category_performance=category_performance,
        sales_by_day=sales_by_day,
    )


@bp.route("/menu", methods=["GET", "POST"])
def manage_menu():
    if request.method == "POST":
        name = request.form.get("name")
        description = request.form.get("description")
        try:
            price = float(request.form.get("price"))
        except (TypeError, ValueError):
            flash("Invalid price.", "error")
            return redirect(url_for("admin.manage_menu"))
        try:
            category_id = int(request.form.get("category_id"))
        except (TypeError, ValueError):
            flash("Invalid category.", "error")
            return redirect(url_for("admin.manage_menu"))

        try:
            uploaded_image = save_uploaded_menu_image(request.files.get("image_file"))
            image = uploaded_image or _resolve_admin_menu_image(
                None if uploaded_image else request.form.get("image"),
                name,
            )
        except ValueError as exc:
            flash(str(exc), "error")
            return redirect(url_for("admin.manage_menu"))

        item = MenuItem(
            name=name,
            description=description,
            price=price,
            category_id=category_id,
            image=image,
        )
        db.session.add(item)
        db.session.commit()
        flash("Menu item added!", "success")
        return redirect(url_for("admin.manage_menu"))

    page = request.args.get("page", 1, type=int)
    items = MenuItem.query.order_by(MenuItem.id.desc()).all()
    categories = Category.query.all()
    return render_template("admin/manage_menu.html", items=items, categories=categories)


@bp.route("/menu/edit/<int:item_id>", methods=["POST"])
def edit_menu_item(item_id):
    item = MenuItem.query.get_or_404(item_id)
    item.name = request.form.get("name")
    item.description = request.form.get("description")
    try:
        item.price = float(request.form.get("price"))
    except (TypeError, ValueError):
        flash("Invalid price.", "error")
        return redirect(url_for("admin.manage_menu"))
    try:
        item.category_id = int(request.form.get("category_id"))
    except (TypeError, ValueError):
        flash("Invalid category.", "error")
        return redirect(url_for("admin.manage_menu"))

    try:
        uploaded_image = save_uploaded_menu_image(request.files.get("image_file"))
        item.image = uploaded_image or _resolve_admin_menu_image(
            None if uploaded_image else request.form.get("image"),
            item.name,
        )
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("admin.manage_menu"))

    item.is_available = "is_available" in request.form
    db.session.commit()
    flash("Item updated!", "success")
    return redirect(url_for("admin.manage_menu"))


@bp.route("/menu/delete/<int:item_id>")
def delete_menu_item(item_id):
    item = MenuItem.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    flash("Item deleted!", "success")
    return redirect(url_for("admin.manage_menu"))


@bp.route("/orders")
def manage_orders():
    page = request.args.get("page", 1, type=int)
    per_page = 20
    status = request.args.get("status")
    query = Order.query
    if status:
        query = query.filter_by(status=status)
    pagination = query.order_by(Order.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return render_template(
        "admin/manage_orders.html",
        orders=pagination.items,
        pagination=pagination,
        status=status,
    )


@bp.route("/order/update/<int:order_id>", methods=["POST"])
def update_order(order_id):
    order = Order.query.get_or_404(order_id)
    order.status = request.form.get("status")
    db.session.commit()
    flash("Order updated!", "success")
    return redirect(url_for("admin.manage_orders"))


@bp.route("/order/delete/<int:order_id>")
def delete_order(order_id):
    order = Order.query.get_or_404(order_id)
    for item in order.items:
        db.session.delete(item)
    db.session.delete(order)
    db.session.commit()
    flash("Order deleted!", "success")
    return redirect(url_for("admin.manage_orders"))


@bp.route("/reservations")
def manage_reservations():
    page = request.args.get("page", 1, type=int)
    per_page = 20
    pagination = (
        Reservation.query.order_by(
            Reservation.created_at.desc(), Reservation.id.desc()
        ).paginate(page=page, per_page=per_page, error_out=False)
    )
    return render_template(
        "admin/manage_reservations.html",
        reservations=pagination.items,
        pagination=pagination,
    )


@bp.route("/reservations/live")
def reservations_live():
    reservations = (
        Reservation.query.order_by(
            Reservation.created_at.desc(), Reservation.id.desc()
        ).all()
    )

    def _serialize(r):
        return {
            "id": r.id,
            "name": r.name,
            "phone": r.phone,
            "guests": r.guests,
            "date_label": r.date.strftime("%B %d, %Y"),
            "time_label": r.time.strftime("%I:%M %p"),
            "created_label": r.created_at.strftime("%B %d, %Y - %I:%M %p")
            if r.created_at
            else None,
            "status": r.status,
            "notes": r.notes or "",
        }

    return jsonify({
        "reservations": [_serialize(r) for r in reservations],
        "pending_count": sum(1 for r in reservations if r.status == "pending"),
        "updated_at": datetime.now().isoformat(timespec="seconds"),
    })


@bp.route("/reservation/update/<int:res_id>", methods=["POST"])
def update_reservation(res_id):
    reservation = Reservation.query.get_or_404(res_id)
    reservation.status = request.form.get("status")
    db.session.commit()
    flash("Reservation updated!", "success")
    return redirect(url_for("admin.manage_reservations"))
