from datetime import datetime, time, timedelta

from ..models import (
    MenuItem, Category, Order, OrderItem,
    Reservation, Review, Table, User,
)
from ..extensions import db


def get_dashboard_stats():
    now = datetime.now()
    today = now.date()
    today_start = datetime.combine(today, time.min)
    week_start = today - timedelta(days=6)

    total_orders = Order.query.count()
    pending_orders = Order.query.filter_by(status="pending").count()
    active_orders = Order.query.filter(
        Order.status.in_(("pending", "confirmed"))
    ).count()
    completed_orders = Order.query.filter_by(status="completed").count()
    total_revenue = db.session.query(db.func.sum(Order.total)).scalar() or 0
    cancelled_orders = Order.query.filter_by(status="cancelled").count()
    total_reservations = Reservation.query.count()
    total_customers = User.query.filter(User.is_admin.is_(False)).count()
    total_tables = Table.query.count()
    available_tables = Table.query.filter(Table.is_available.is_(True)).count()
    seating_capacity = (
        db.session.query(db.func.coalesce(db.func.sum(Table.capacity), 0))
        .filter(Table.is_available.is_(True))
        .scalar()
        or 0
    )
    recent_orders = (
        Order.query.order_by(Order.created_at.desc()).limit(6).all()
    )

    today_orders = (
        Order.query.filter(Order.created_at >= today_start).count()
    )
    today_revenue = (
        db.session.query(db.func.sum(Order.total))
        .filter(Order.created_at >= today_start)
        .scalar()
        or 0
    )
    average_order_value = (total_revenue / total_orders) if total_orders else 0
    completion_rate = (
        (completed_orders / total_orders) * 100 if total_orders else 0
    )
    confirmed_reservations = Reservation.query.filter_by(
        status="confirmed"
    ).count()
    pending_reservations = Reservation.query.filter_by(status="pending").count()
    today_reservations = Reservation.query.filter(
        Reservation.date == today, Reservation.status != "cancelled"
    ).count()
    today_guest_count = (
        db.session.query(db.func.coalesce(db.func.sum(Reservation.guests), 0))
        .filter(
            Reservation.date == today,
            Reservation.status.in_(("pending", "confirmed", "completed")),
        )
        .scalar()
        or 0
    )
    average_rating = (
        db.session.query(db.func.avg(Review.rating)).scalar() or 0
    )
    recent_reviews = (
        Review.query.order_by(Review.created_at.desc()).limit(4).all()
    )
    upcoming_reservations = [
        r
        for r in Reservation.query.filter(
            Reservation.date >= today,
            Reservation.status.in_(("pending", "confirmed")),
        )
        .order_by(Reservation.date.asc(), Reservation.time.asc())
        .all()
        if datetime.combine(r.date, r.time) >= now
    ][:5]

    return {
        "total_orders": total_orders,
        "pending_orders": pending_orders,
        "active_orders": active_orders,
        "completed_orders": completed_orders,
        "cancelled_orders": cancelled_orders,
        "total_revenue": total_revenue,
        "total_reservations": total_reservations,
        "total_customers": total_customers,
        "total_tables": total_tables,
        "available_tables": available_tables,
        "seating_capacity": seating_capacity,
        "recent_orders": recent_orders,
        "today_orders": today_orders,
        "today_revenue": today_revenue,
        "average_order_value": average_order_value,
        "completion_rate": completion_rate,
        "confirmed_reservations": confirmed_reservations,
        "pending_reservations": pending_reservations,
        "today_reservations": today_reservations,
        "today_guest_count": today_guest_count,
        "average_rating": average_rating,
        "recent_reviews": recent_reviews,
        "upcoming_reservations": upcoming_reservations,
        "admin_action_count": pending_orders + pending_reservations,
    }


def get_status_breakdown(total_orders):
    status_counts = {
        status: count
        for status, count in db.session.query(
            Order.status, db.func.count(Order.id)
        ).group_by(Order.status)
    }
    status_meta = {
        "pending": ("Pending", "badge-warning"),
        "confirmed": ("Confirmed", "badge-success"),
        "completed": ("Completed", "badge-success"),
        "cancelled": ("Cancelled", "badge-error"),
    }
    breakdown = []
    for status in ["pending", "confirmed", "completed", "cancelled"]:
        count = status_counts.get(status, 0)
        label, badge_class = status_meta[status]
        breakdown.append({
            "key": status,
            "label": label,
            "count": count,
            "percent": ((count / total_orders) * 100) if total_orders else 0,
            "badge_class": badge_class,
        })
    return breakdown


def get_top_items(limit=5):
    quantity_label = db.func.coalesce(
        db.func.sum(OrderItem.quantity), 0
    ).label("total_quantity")
    revenue_label = db.func.coalesce(
        db.func.sum(OrderItem.quantity * OrderItem.price), 0
    ).label("total_revenue")
    return (
        db.session.query(
            OrderItem.item_name.label("item_name"),
            quantity_label,
            revenue_label,
        )
        .group_by(OrderItem.item_name)
        .order_by(
            quantity_label.desc(), revenue_label.desc(), OrderItem.item_name.asc()
        )
        .limit(limit)
        .all()
    )


def get_category_performance(limit=6):
    quantity_label = db.func.coalesce(
        db.func.sum(OrderItem.quantity), 0
    ).label("total_quantity")
    revenue_label = db.func.coalesce(
        db.func.sum(OrderItem.quantity * OrderItem.price), 0
    ).label("total_revenue")
    return (
        db.session.query(
            Category.name.label("category_name"),
            Category.icon.label("category_icon"),
            quantity_label,
            revenue_label,
        )
        .outerjoin(MenuItem, MenuItem.category_id == Category.id)
        .outerjoin(OrderItem, OrderItem.menu_item_id == MenuItem.id)
        .group_by(Category.id)
        .order_by(
            revenue_label.desc(), quantity_label.desc(), Category.name.asc()
        )
        .limit(limit)
        .all()
    )


def get_sales_by_day(days=7):
    today = datetime.now().date()
    week_start = today - timedelta(days=days - 1)

    rows = (
        db.session.query(
            db.func.date(Order.created_at).label("day"),
            db.func.count(Order.id).label("order_count"),
            db.func.coalesce(db.func.sum(Order.total), 0).label("revenue"),
        )
        .filter(
            Order.created_at >= datetime.combine(week_start, time.min)
        )
        .group_by(db.func.date(Order.created_at))
        .order_by(db.func.date(Order.created_at).asc())
        .all()
    )
    sales_lookup = {
        row.day: {
            "order_count": int(row.order_count or 0),
            "revenue": float(row.revenue or 0),
        }
        for row in rows
    }
    sales_by_day = []
    max_daily_revenue = 0
    for day_offset in range(days):
        current_day = week_start + timedelta(days=day_offset)
        values = sales_lookup.get(
            current_day.isoformat(), {"order_count": 0, "revenue": 0.0}
        )
        max_daily_revenue = max(max_daily_revenue, values["revenue"])
        sales_by_day.append({
            "date": current_day,
            "label": current_day.strftime("%a"),
            "full_label": current_day.strftime("%b %d"),
            "order_count": values["order_count"],
            "revenue": values["revenue"],
        })
    for day in sales_by_day:
        day["bar_width"] = (
            (day["revenue"] / max_daily_revenue) * 100
            if max_daily_revenue
            else 0
        )
    return sales_by_day
