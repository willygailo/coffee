from flask import Blueprint, render_template, request, url_for
from sqlalchemy.orm import selectinload
from ..models import MenuItem, Category
from ..extensions import db

bp = Blueprint("menu", __name__, url_prefix="/menu")


def _parse_price(value):
    try:
        return float(value) if value else None
    except (TypeError, ValueError):
        return None


@bp.route("/")
def index():
    search_query = request.args.get("q", "").strip()
    category_id = request.args.get("category", type=int)
    sort = request.args.get("sort", "featured").strip() or "featured"
    min_price_input = request.args.get("min_price", "").strip()
    max_price_input = request.args.get("max_price", "").strip()

    min_price = _parse_price(min_price_input)
    max_price = _parse_price(max_price_input)

    if min_price is not None and max_price is not None and min_price > max_price:
        min_price, max_price = max_price, min_price
        min_price_input = f"{min_price:g}"
        max_price_input = f"{max_price:g}"

    items_query = MenuItem.query.options(selectinload(MenuItem.category)).filter(
        MenuItem.is_available.is_(True)
    )

    if search_query:
        term = f"%{search_query}%"
        items_query = items_query.outerjoin(Category).filter(
            db.or_(
                MenuItem.name.ilike(term),
                MenuItem.description.ilike(term),
                Category.name.ilike(term),
            )
        )

    if category_id:
        items_query = items_query.filter(MenuItem.category_id == category_id)

    if min_price is not None:
        items_query = items_query.filter(MenuItem.price >= min_price)

    if max_price is not None:
        items_query = items_query.filter(MenuItem.price <= max_price)

    if sort == "price_asc":
        items_query = items_query.order_by(MenuItem.price.asc(), MenuItem.name.asc())
    elif sort == "price_desc":
        items_query = items_query.order_by(MenuItem.price.desc(), MenuItem.name.asc())
    elif sort == "name_asc":
        items_query = items_query.order_by(MenuItem.name.asc())
    elif sort == "name_desc":
        items_query = items_query.order_by(MenuItem.name.desc())
    elif sort == "newest":
        items_query = items_query.order_by(MenuItem.created_at.desc(), MenuItem.id.desc())
    else:
        sort = "featured"
        items_query = items_query.order_by(MenuItem.category_id.asc(), MenuItem.id.asc())

    items = items_query.all()
    categories = Category.query.order_by(Category.id.asc()).all()
    has_active_filters = bool(
        search_query or category_id or min_price_input or max_price_input or sort != "featured"
    )

    def menu_url_for(category=None):
        return url_for(
            "menu.index",
            category=category,
            q=search_query or None,
            min_price=min_price_input or None,
            max_price=max_price_input or None,
            sort=sort if sort != "featured" else None,
        )

    category_urls = {None: menu_url_for()}
    for category in categories:
        category_urls[category.id] = menu_url_for(category=category.id)

    sort_options = [
        ("featured", "Featured"),
        ("price_asc", "Price: Low to High"),
        ("price_desc", "Price: High to Low"),
        ("name_asc", "Name: A to Z"),
        ("name_desc", "Name: Z to A"),
        ("newest", "Newest"),
    ]
    sort_label_lookup = {value: label for value, label in sort_options}
    selected_category = next(
        (category for category in categories if category.id == category_id), None
    )

    return render_template(
        "user/menu.html",
        items=items,
        categories=categories,
        search_query=search_query,
        selected_category_id=category_id,
        min_price_input=min_price_input,
        max_price_input=max_price_input,
        sort=sort,
        sort_options=sort_options,
        has_active_filters=has_active_filters,
        category_urls=category_urls,
        result_count=len(items),
        clear_filters_url=url_for("menu.index"),
        selected_category=selected_category,
        selected_sort_label=sort_label_lookup.get(sort, "Featured"),
    )


@bp.route("/item/<int:item_id>")
def detail(item_id):
    item = MenuItem.query.get_or_404(item_id)
    return render_template("user/menu_detail.html", item=item)
