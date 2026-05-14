from flask import Blueprint, jsonify, request
from sqlalchemy.orm import selectinload
from ..models import MenuItem, Category
from ..utils.images import resolve_menu_image
from ..extensions import csrf

bp = Blueprint("api", __name__, url_prefix="/api")


@bp.route("/menu")
def get_menu():
    category_id = request.args.get("category")
    if category_id:
        items = (
            MenuItem.query.options(selectinload(MenuItem.category))
            .filter_by(category_id=category_id, is_available=True)
            .all()
        )
    else:
        items = (
            MenuItem.query.options(selectinload(MenuItem.category))
            .filter_by(is_available=True)
            .all()
        )
    return jsonify(
        [
            {
                "id": i.id,
                "name": i.name,
                "description": i.description,
                "price": i.price,
                "image": resolve_menu_image(i),
                "category": i.category.name if i.category else None,
            }
            for i in items
        ]
    )


@bp.route("/categories")
def get_categories():
    categories = Category.query.all()
    return jsonify([{"id": c.id, "name": c.name, "icon": c.icon} for c in categories])


@bp.route("/menu/ratings")
def get_menu_ratings():
    from ..models import Review
    from ..extensions import db

    raw_ids = request.args.get("ids", "")
    item_ids = []
    seen_ids = set()
    for chunk in raw_ids.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        try:
            parsed = int(chunk)
        except ValueError:
            continue
        if parsed > 0 and parsed not in seen_ids:
            seen_ids.add(parsed)
            item_ids.append(parsed)

    if not item_ids:
        return jsonify({})

    rows = (
        db.session.query(
            Review.menu_item_id.label("item_id"),
            db.func.avg(Review.rating).label("average"),
            db.func.count(Review.id).label("count"),
        )
        .filter(Review.menu_item_id.in_(item_ids))
        .group_by(Review.menu_item_id)
        .all()
    )

    return jsonify(
        {
            str(row.item_id): {
                "average": round(float(row.average), 1) if row.average else 0,
                "count": int(row.count or 0),
            }
            for row in rows
        }
    )


@csrf.exempt
@bp.route("/cart/add", methods=["POST"])
def add_to_cart():
    from flask import session

    data = request.get_json()
    item_id = str(data.get("item_id"))
    quantity = data.get("quantity", 1)

    cart = session.get("cart", {})
    cart[item_id] = cart.get(item_id, 0) + quantity
    session["cart"] = cart
    return jsonify({"success": True, "cart_count": sum(cart.values())})


@bp.route("/cart")
def get_cart():
    from flask import session

    cart = session.get("cart", {})
    items = []
    total = 0
    for item_id, qty in cart.items():
        item = MenuItem.query.get(int(item_id))
        if item:
            items.append(
                {
                    "id": item.id,
                    "name": item.name,
                    "price": item.price,
                    "quantity": qty,
                    "subtotal": item.price * qty,
                }
            )
            total += item.price * qty
    return jsonify({"items": items, "total": total})


@csrf.exempt
@bp.route("/cart/remove", methods=["POST"])
def remove_from_cart():
    from flask import session

    data = request.get_json()
    item_id = str(data.get("item_id"))

    cart = session.get("cart", {})
    cart.pop(item_id, None)
    session["cart"] = cart
    return jsonify({"success": True, "cart_count": sum(cart.values())})


@bp.route("/menu/<int:item_id>/reviews")
def get_reviews(item_id):
    from ..models import Review

    reviews = (
        Review.query.filter_by(menu_item_id=item_id)
        .order_by(Review.created_at.desc())
        .all()
    )
    return jsonify(
        [
            {
                "id": r.id,
                "user_name": r.user.name,
                "rating": r.rating,
                "comment": r.comment,
                "created_at": r.created_at.strftime("%B %d, %Y"),
            }
            for r in reviews
        ]
    )


@csrf.exempt
@bp.route("/menu/<int:item_id>/reviews", methods=["POST"])
def add_review(item_id):
    from flask_login import current_user
    from ..models import Review

    if not current_user.is_authenticated:
        return jsonify({"error": "Login required"}), 401

    data = request.get_json()
    rating = int(data.get("rating", 5))
    comment = data.get("comment", "")

    if rating < 1 or rating > 5:
        return jsonify({"error": "Rating must be 1-5"}), 400

    review = Review(
        user_id=current_user.id, menu_item_id=item_id, rating=rating, comment=comment
    )
    from ..extensions import db

    db.session.add(review)
    db.session.commit()
    return jsonify({"success": True})


@bp.route("/menu/<int:item_id>/rating")
def get_rating(item_id):
    from ..models import Review
    from ..extensions import db

    avg = (
        db.session.query(db.func.avg(Review.rating))
        .filter_by(menu_item_id=item_id)
        .scalar()
    )
    count = Review.query.filter_by(menu_item_id=item_id).count()
    return jsonify({"average": round(avg, 1) if avg else 0, "count": count})


@bp.route("/order/<int:order_id>/track")
def track_order(order_id):
    from flask_login import current_user
    from ..models import Order

    order = Order.query.get_or_404(order_id)
    if current_user.is_authenticated and (
        current_user.id == order.user_id or current_user.is_admin
    ):
        status_timeline = []
        if order.status in ["pending", "confirmed", "completed"]:
            status_timeline.append(
                {
                    "status": "Order Placed",
                    "completed": True,
                    "time": order.created_at.strftime("%I:%M %p")
                    if order.created_at
                    else None,
                }
            )
        if order.status in ["confirmed", "completed"]:
            status_timeline.append(
                {"status": "Preparing", "completed": True, "time": None}
            )
        if order.status in ["completed"]:
            status_timeline.append(
                {"status": "Ready for Pickup", "completed": True, "time": None}
            )
        if order.status == "cancelled":
            status_timeline.append(
                {"status": "Cancelled", "completed": True, "time": None}
            )

        return jsonify(
            {
                "order_id": order.id,
                "status": order.status,
                "total": order.total,
                "timeline": status_timeline,
            }
        )
    return jsonify({"error": "Unauthorized"}), 401
