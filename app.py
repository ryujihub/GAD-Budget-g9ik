import os
import sqlite3

from dotenv import load_dotenv
from datetime import datetime
from decimal import Decimal, InvalidOperation
from functools import wraps

from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for
from flask_apscheduler import APScheduler

from gad_store import BudgetStore, make_store
from sheets_sync import SheetsSync

load_dotenv()


APP_NAME = "GAD Budget Monitoring" # Hardened Sync & Clean DB v2
DB_FILENAME = "gad_budget.db"

# Path to your Google service-account credentials JSON.
# Loaded from GOOGLE_APPLICATION_CREDENTIALS in .env
CREDENTIALS_FILE = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "credentials.json")


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "dev-secret-change-me")
    app.config["DATABASE"] = os.path.join(app.root_path, DB_FILENAME)

    # Google Sheets sync helper (credentials loaded lazily on first use)
    sync = SheetsSync(CREDENTIALS_FILE)
    app.extensions["sheets_sync"] = sync

    store = make_store(app.config["DATABASE"], sync)
    app.extensions["budget_store"] = store

    # --- Startup Sync ---
    if os.environ.get("STARTUP_SYNC") == "true":
        try:
            print(f"[{datetime.now()}] Initial startup sync...")
            sync.full_sync(app.config["DATABASE"])
            print(f"[{datetime.now()}] Startup sync complete.")
        except Exception as e:
            print(f"[{datetime.now()}] Startup sync failed: {e}")

    # --- Background Scheduler for 5-minute Auto-Sync ---
    scheduler = APScheduler()
    app.config["SCHEDULER_API_ENABLED"] = False # We don't need the API
    scheduler.init_app(app)

    @scheduler.task("interval", id="sync_job", seconds=15, misfire_grace_time=15, coalesce=True)
    def scheduled_sync():
        with app.app_context():
            print(f"[{datetime.now()}] Starting background sync...")
            try:
                # Use a fresh sync instance if needed or the extension one
                res = sync.full_sync(app.config["DATABASE"])
                if res["ok"]:
                    print(f"[{datetime.now()}] Background sync complete.")
                else:
                    print(f"[{datetime.now()}] Background sync failed: {res.get('error')}")
            except Exception as e:
                print(f"[{datetime.now()}] Background sync error: {e}")

    ADMIN_USER = "ADMIN"
    ADMIN_PASS = "gadmontalban"

    def login_required(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not session.get("logged_in"):
                flash("Please login to access this page.", "warning")
                return redirect(url_for("login", next=request.url))
            return f(*args, **kwargs)
        return decorated_function

    if not app.debug or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        scheduler.start()
        print(f"[{datetime.now()}] Background scheduler started.")

    @app.get("/")
    def welcome():
        return render_template("welcome.html", app_name=APP_NAME)


    @app.get("/tables")
    @login_required
    def tables():
        s = get_store(app)
        filters = {
            "office": (request.args.get("office") or "").strip(),
            "status": (request.args.get("status") or "").strip(),
            "q": (request.args.get("q") or "").strip(),
        }
        items = s.list_items(filters=filters)
        print(f"DEBUG: items count in app.py: {len(items)}")
        distinct = s.distinct()

        aip_programs = s.list_aip_programs()
        expenditures = s.list_expenditures()
        next_no = s.get_next_no()

        return render_template(
            "tables.html",
            app_name=APP_NAME,
            items=items,
            distinct=distinct,
            filters=filters,
            aip_programs=aip_programs,
            expenditures=expenditures,
            next_no=next_no,
        )

    @app.post("/add")
    @login_required
    def add_budget():
        s = get_store(app)
        data = parse_budget_form(request.form)
        if not data["ok"]:
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"ok": False, "error": data["error"]}), 400
            flash(data["error"], "danger")
            return redirect(url_for("tables"))


        try:
            new_id = s.add_item(data)
        except sqlite3.IntegrityError:
            msg = "A database integrity error occurred. Please check your inputs."
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"ok": False, "error": msg}), 409
            flash(msg, "warning")
            return redirect(url_for("tables"))

        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            new_item = s.get_item(new_id)
            return jsonify({"ok": True, "message": "Record added.", "item": dict(new_item)})

        flash("Record added successfully.", "success")
        return redirect(url_for("tables"))

    @app.get("/tables/<int:item_id>/json")
    @login_required
    def get_budget_json(item_id: int):
        s = get_store(app)
        row = s.get_item(item_id)
        if row is None:
            return jsonify({"ok": False, "error": "Item not found"}), 404
        return jsonify(dict(row))

    @app.get("/tables/<int:item_id>/edit")
    @login_required
    def edit_budget(item_id: int):
        s = get_store(app)
        row = s.get_item(item_id)
        if row is None:
            flash("Item not found.", "warning")
            return redirect(url_for("tables"))
        aip_programs = s.list_aip_programs()
        expenditures = s.list_expenditures()
        distinct = s.distinct()
        return render_template(
            "edit.html", 
            app_name=APP_NAME, 
            item=row,
            aip_programs=aip_programs,
            expenditures=expenditures,
            distinct=distinct
        )

    @app.post("/tables/<int:item_id>/edit")
    @login_required
    def edit_budget_post(item_id: int):
        s = get_store(app)
        existing = s.get_item(item_id)
        if existing is None:
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"ok": False, "error": "Item not found"}), 404
            flash("Item not found.", "warning")
            return redirect(url_for("tables"))

        data = parse_budget_form(request.form)
        if not data["ok"]:
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"ok": False, "error": data["error"]}), 400
            flash(data["error"], "danger")
            return redirect(url_for("edit_budget", item_id=item_id))

        s.update_item(item_id, data)

        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            updated_item = s.get_item(item_id)
            return jsonify({"ok": True, "message": "Record updated.", "item": dict(updated_item)})

        flash("Record updated successfully.", "success")
        return redirect(url_for("tables"))

    @app.post("/tables/<int:item_id>/delete")
    @login_required
    def delete_budget(item_id: int):
        s = get_store(app)
        s.delete_item(item_id)

        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return jsonify({"ok": True, "message": "Record deleted."})

        flash("Record deleted.", "success")
        return redirect(url_for("tables"))

    # ── Auth ───────────────────
    @app.route("/login", methods=["GET", "POST"])
    def login():
        if session.get("logged_in"):
            return redirect(url_for("summary"))
        
        if request.method == "POST":
            username = request.form.get("username")
            password = request.form.get("password")
            if username == ADMIN_USER and password == ADMIN_PASS:
                session["logged_in"] = True
                flash("Welcome back, Admin!", "success")
                next_page = request.args.get("next")
                return redirect(next_page or url_for("summary"))
            else:
                flash("Invalid credentials.", "danger")
        
        return render_template("login.html", app_name=APP_NAME)

    @app.post("/logout")
    def logout():
        session.pop("logged_in", None)
        flash("Logged out successfully.", "info")
        return redirect(url_for("welcome"))


    # ──────────────────────────────────
    # NEW: Summary page
    # ──────────────────────────────────
    @app.get("/summary")
    def summary():
        s = get_store(app)
        data = s.get_summary()
        return render_template(
            "summary.html",
            app_name=APP_NAME,
            grand=data["grand"],
            offices=data["offices"],
        )

    # ──────────────────────────────────
    # NEW: Expenditures page (LBP2)
    # ──────────────────────────────────
    @app.get("/expenditures")
    @login_required
    def expenditures():
        s = get_store(app)
        items = s.list_expenditures()
        return render_template(
            "expenditures.html",
            app_name=APP_NAME,
            items=items,
        )

    # ──────────────────────────────────
    # NEW: AIP Programs page (LBP4)
    # ──────────────────────────────────
    @app.get("/aip-programs")
    @login_required
    def aip_programs():
        s = get_store(app)
        items = s.list_aip_programs()
        return render_template(
            "aip_programs.html",
            app_name=APP_NAME,
            items=items,
        )

    # --- Expenditures CRUD ---
    @app.post("/expenditures/add")
    @login_required
    def add_expenditure():
        s = get_store(app)
        data = parse_expenditure_form(request.form)
        if not data["ok"]:
            flash(data["error"], "danger")
            return redirect(url_for("expenditures"))
        new_id = s.add_expenditure(data)

        flash("Expenditure added.", "success")
        return redirect(url_for("expenditures"))

    @app.get("/expenditures/<int:item_id>/edit")
    @login_required
    def edit_expenditure(item_id: int):
        s = get_store(app)
        row = s.get_expenditure(item_id)
        if not row:
            flash("Not found.", "warning")
            return redirect(url_for("expenditures"))
        return render_template("edit_expenditure.html", app_name=APP_NAME, item=row)

    @app.post("/expenditures/<int:item_id>/edit")
    @login_required
    def edit_expenditure_post(item_id: int):
        s = get_store(app)
        data = parse_expenditure_form(request.form)
        if not data["ok"]:
            flash(data["error"], "danger")
            return redirect(url_for("edit_expenditure", item_id=item_id))
        s.update_expenditure(item_id, data)

        flash("Expenditure updated.", "success")
        return redirect(url_for("expenditures"))

    @app.post("/expenditures/<int:item_id>/delete")
    @login_required
    def delete_expenditure(item_id: int):
        s = get_store(app)
        s.delete_expenditure(item_id)

        flash("Expenditure deleted.", "success")
        return redirect(url_for("expenditures"))

    # --- AIP Programs CRUD ---
    @app.post("/aip-programs/add")
    @login_required
    def add_aip_program():
        s = get_store(app)
        data = parse_aip_form(request.form)
        if not data["ok"]:
            flash(data["error"], "danger")
            return redirect(url_for("aip_programs"))
        new_id = s.add_aip_program(data)

        flash("AIP Program added.", "success")
        return redirect(url_for("aip_programs"))

    @app.get("/aip-programs/<int:item_id>/edit")
    @login_required
    def edit_aip_program(item_id: int):
        s = get_store(app)
        row = s.get_aip_program(item_id)
        if not row:
            flash("Not found.", "warning")
            return redirect(url_for("aip_programs"))
        return render_template("edit_aip_program.html", app_name=APP_NAME, item=row)

    @app.post("/aip-programs/<int:item_id>/edit")
    @login_required
    def edit_aip_program_post(item_id: int):
        s = get_store(app)
        data = parse_aip_form(request.form)
        if not data["ok"]:
            flash(data["error"], "danger")
            return redirect(url_for("edit_aip_program", item_id=item_id))
        s.update_aip_program(item_id, data)

        flash("AIP Program updated.", "success")
        return redirect(url_for("aip_programs"))

    @app.post("/aip-programs/<int:item_id>/delete")
    @login_required
    def delete_aip_program(item_id: int):
        s = get_store(app)
        s.delete_aip_program(item_id)

        flash("AIP Program deleted.", "success")
        return redirect(url_for("aip_programs"))


    return app


def get_store(app: Flask) -> BudgetStore:
    return app.extensions["budget_store"]


def get_sync(app: Flask) -> SheetsSync | None:
    """Return the SheetsSync instance, or None if credentials file is absent."""
    sync: SheetsSync = app.extensions.get("sheets_sync")
    if sync is None:
        return None
    creds = CREDENTIALS_FILE
    if not os.path.exists(creds):
        return None
    return sync


def parse_budget_form(form) -> dict:
    office = (form.get("office") or "").strip()
    status = (form.get("status") or "").strip() or "Pending"

    if not office:
        return {"ok": False, "error": "Office is required."}

    try:
        pow_proposed_budget = to_money(form.get("pow_proposed_budget"))
        ppa_allotted_budget = to_money(form.get("ppa_allotted_budget"))
        proposed_budget = to_money(form.get("proposed_budget"))
        actual_obligation = to_money(form.get("actual_obligation"))
        actual_remaining_budget = to_money(form.get("actual_remaining_budget"))
    except ValueError as e:
        return {"ok": False, "error": str(e)}

    return {
        "ok": True,
        "no": (form.get("no") or "").strip(),
        "date": (form.get("date") or "").strip(),
        "office": office,
        "status": status,
        "particulars": (form.get("particulars") or "").strip(),
        "pow_title": (form.get("pow_title") or "").strip(),
        "pow_date_of_activity": (form.get("pow_date_of_activity") or "").strip(),
        "pow_proposed_budget": float(pow_proposed_budget),
        "reference_code": (form.get("reference_code") or "").strip(),
        "ppa_allotted_budget": float(ppa_allotted_budget),
        "ppa_description": (form.get("ppa_description") or "").strip(),
        "accounts": (form.get("accounts") or "").strip(),
        "account_code": (form.get("account_code") or "").strip(),
        "proposed_budget": float(proposed_budget),
        "actual_obligation": float(actual_obligation),
        "payee": (form.get("payee") or "").strip(),
        "caf": (form.get("caf") or "").strip(),
        "obligation_number": (form.get("obligation_number") or "").strip(),
        "venue_food_honorarium": (form.get("venue_food_honorarium") or "").strip(),
        "actual_remaining_budget": float(actual_remaining_budget),
        "remarks": (form.get("remarks") or "").strip(),
    }


def parse_expenditure_form(form) -> dict:
    obj_name = (form.get("object_name") or "").strip()
    if not obj_name:
        return {"ok": False, "error": "Object name is required."}
    try:
        allotted = to_money(form.get("allotted_budget"))
        earnmarked = to_money(form.get("earnmarked"))
        obligated = to_money(form.get("actual_obligated"))
    except ValueError as e:
        return {"ok": False, "error": str(e)}

    return {
        "ok": True,
        "no": (form.get("no") or "").strip(),
        "object_name": obj_name,
        "account_code": (form.get("account_code") or "").strip(),
        "allotted_budget": float(allotted),
        "earnmarked": float(earnmarked),
        "actual_obligated": float(obligated),
    }


def parse_aip_form(form) -> dict:
    desc = (form.get("description") or "").strip()
    if not desc:
        return {"ok": False, "error": "Description is required."}
    try:
        ps = to_money(form.get("ps_budget"))
        mooe = to_money(form.get("mooe_budget"))
        co = to_money(form.get("co_budget"))
        earn = to_money(form.get("earnmarked"))
        obl = to_money(form.get("obligated"))
    except ValueError as e:
        return {"ok": False, "error": str(e)}

    return {
        "ok": True,
        "ref_code": (form.get("ref_code") or "").strip(),
        "office": (form.get("office") or "").strip(),
        "description": desc,
        "ps_budget": float(ps),
        "mooe_budget": float(mooe),
        "co_budget": float(co),
        "earnmarked": float(earn),
        "obligated": float(obl),
        "status": (form.get("status") or "").strip(),
        "quarterly_schedule": (form.get("quarterly_schedule") or "").strip(),
        "is_header": 1 if form.get("is_header") == "on" else 0,
    }


def to_money(val) -> Decimal:
    s = (val or "").strip()
    if not s:
        return Decimal("0")
    s = s.replace(",", "")
    try:
        d = Decimal(s)
    except InvalidOperation:
        raise ValueError("Amounts must be numeric (example: 120000 or 120000.50).")
    return d.quantize(Decimal("0.01"))


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
