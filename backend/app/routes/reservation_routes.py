from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from ..models import Reservation, Table
from ..extensions import db
from datetime import datetime


bp = Blueprint("reservation", __name__, url_prefix="/reservation")
ACTIVE_RESERVATION_STATUSES = ("pending", "confirmed")


def _parse_reservation_inputs(date_value, time_value):
    if not date_value or not time_value:
        return None, None

    try:
        date_obj = datetime.strptime(date_value, "%Y-%m-%d").date()
        time_obj = datetime.strptime(time_value, "%H:%M").time()
    except ValueError:
        return None, None

    return date_obj, time_obj


def _is_past_reservation(date_obj, time_obj):
    return datetime.combine(date_obj, time_obj) < datetime.now()


def _find_available_table(date_obj, time_obj, guests):
    tables = (
        Table.query.filter(Table.is_available.is_(True))
        .order_by(Table.capacity.asc(), Table.table_number.asc())
        .all()
    )

    reservations = (
        Reservation.query.filter(
            Reservation.date == date_obj,
            Reservation.time == time_obj,
            Reservation.status.in_(ACTIVE_RESERVATION_STATUSES),
        )
        .order_by(Reservation.guests.asc(), Reservation.id.asc())
        .all()
    )

    available_tables = list(tables)
    for reservation in reservations:
        for index, table in enumerate(available_tables):
            if table.capacity >= reservation.guests:
                available_tables.pop(index)
                break

    for table in available_tables:
        if table.capacity >= guests:
            return table

    return None


@bp.route("/")
def index():
    return render_template("user/reservation.html")


@bp.route("/check-availability", methods=["POST"])
def check_availability():
    date = request.form.get("date")
    time = request.form.get("time")
    try:
        guests = int(request.form.get("guests", 2))
    except (TypeError, ValueError):
        return jsonify({"available": False, "message": "Please select a valid guest count"})

    if not date or not time:
        return jsonify({"available": False, "message": "Please select date and time"})

    date_obj, time_obj = _parse_reservation_inputs(date, time)
    if not date_obj or not time_obj:
        return jsonify({"available": False, "message": "Please enter a valid date and time"})

    if guests <= 0:
        return jsonify({"available": False, "message": "Please select a valid guest count"})

    if _is_past_reservation(date_obj, time_obj):
        return jsonify({"available": False, "message": "Please choose a future date and time"})

    available_table = _find_available_table(date_obj, time_obj, guests)
    if available_table:
        return jsonify(
            {
                "available": True,
                "message": f"Table {available_table.table_number} is available!",
            }
        )

    return jsonify(
        {
            "available": False,
            "message": f"No tables available for {guests} guests at this time",
        }
    )


@bp.route("/", methods=["POST"])
def create():
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    def _json_or_redirect(message, status_code=400):
        if is_ajax:
            return jsonify({"success": False, "error": message}), status_code
        flash(message, "error")
        return redirect(url_for("reservation.index"))

    name = request.form.get("name")
    phone = request.form.get("phone")
    date_value = request.form.get("date")
    time_value = request.form.get("time")
    notes = request.form.get("notes")

    if not name or not name.strip():
        return _json_or_redirect("Please enter your name.")

    if not phone or not phone.strip():
        return _json_or_redirect("Please enter your phone number.")

    try:
        guests = int(request.form.get("guests", ""))
    except (TypeError, ValueError):
        return _json_or_redirect("Please select a valid number of guests.")

    date, time = _parse_reservation_inputs(date_value, time_value)
    if not date or not time:
        return _json_or_redirect("Please select a valid reservation date and time.")

    if guests <= 0:
        return _json_or_redirect("Please select a valid number of guests.")

    if _is_past_reservation(date, time):
        return _json_or_redirect("Please choose a future reservation time.")

    available_table = _find_available_table(date, time, guests)
    if not available_table:
        return _json_or_redirect(
            "No tables are available for that schedule. Please choose another time."
        )

    reservation = Reservation(
        user_id=current_user.id if current_user.is_authenticated else None,
        name=name.strip(),
        phone=phone.strip(),
        guests=guests,
        date=date,
        time=time,
        notes=notes,
    )
    db.session.add(reservation)
    db.session.commit()

    if is_ajax:
        return jsonify(
            {
                "success": True,
                "message": "Reservation created successfully!",
                "reservation_id": reservation.id,
                "status": reservation.status,
            }
        )

    flash("Reservation created successfully!", "success")
    return redirect(url_for("reservation.index"))


@bp.route("/my")
@login_required
def my_reservations():
    reservations = (
        Reservation.query.filter_by(user_id=current_user.id)
        .order_by(Reservation.date.desc())
        .all()
    )
    return render_template("user/my_reservations.html", reservations=reservations)


@bp.route("/cancel/<int:res_id>")
@login_required
def cancel_reservation(res_id):
    reservation = Reservation.query.filter_by(
        id=res_id, user_id=current_user.id
    ).first_or_404()
    if reservation.status != "pending":
        flash("Only pending reservations can be cancelled", "error")
        return redirect(url_for("reservation.my_reservations"))
    reservation.status = "cancelled"
    db.session.commit()
    flash("Reservation cancelled!", "success")
    return redirect(url_for("reservation.my_reservations"))
