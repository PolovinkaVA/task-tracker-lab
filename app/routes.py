from __future__ import annotations

from datetime import datetime
from functools import wraps
from http import HTTPStatus

from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from .models import Task, User, db

main_bp = Blueprint("main", __name__, static_folder="static", static_url_path="/static")


def get_current_user() -> User | None:
    user_id = session.get("user_id")
    if not user_id:
        return None
    return db.session.get(User, user_id)


def login_required(view_func):
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if not get_current_user():
            flash("Please log in first.", "error")
            return redirect(url_for("main.login"))
        return view_func(*args, **kwargs)

    return wrapper


def get_task_for_current_user(task_id: int) -> Task:
    current_user = get_current_user()
    task = db.session.get(Task, task_id)
    if task is None:
        abort(HTTPStatus.NOT_FOUND)
    if task.user_id != current_user.id:
        abort(HTTPStatus.FORBIDDEN)
    return task


def validate_task_form(form_data):
    title = form_data.get("title", "").strip()
    description = form_data.get("description", "").strip()
    priority = form_data.get("priority", "medium").strip()
    due_date_raw = form_data.get("due_date", "").strip()

    errors = []

    if not title:
        errors.append("Task title cannot be empty.")
    elif len(title) > 120:
        errors.append("Task title must contain at most 120 characters.")

    if len(description) > 1000:
        errors.append("Description must contain at most 1000 characters.")

    allowed_priorities = {"low", "medium", "high"}
    if priority not in allowed_priorities:
        errors.append("Invalid priority value.")

    due_date = None
    if due_date_raw:
        try:
            due_date = datetime.strptime(due_date_raw, "%Y-%m-%d").date()
        except ValueError:
            errors.append("Incorrect due date format. Use YYYY-MM-DD.")

    task_data = {
        "title": title,
        "description": description,
        "priority": priority,
        "due_date": due_date,
    }
    return task_data, errors


@main_bp.app_context_processor
def inject_current_user():
    return {"current_user": get_current_user()}


@main_bp.route("/")
def index():
    if get_current_user():
        return redirect(url_for("main.task_list"))
    return render_template("index.html")


@main_bp.route("/register", methods=["GET", "POST"])
def register():
    if get_current_user():
        return redirect(url_for("main.task_list"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not username:
            flash("Username is required.", "error")
        elif len(username) < 3:
            flash("Username must contain at least 3 characters.", "error")
        elif len(password) < 6:
            flash("Password must contain at least 6 characters.", "error")
        elif password != confirm_password:
            flash("Passwords do not match.", "error")
        elif User.query.filter_by(username=username).first():
            flash("User with this username already exists.", "error")
        else:
            user = User(username=username)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash("Registration completed. Please log in.", "success")
            return redirect(url_for("main.login"))

    return render_template("register.html")


@main_bp.route("/login", methods=["GET", "POST"])
def login():
    if get_current_user():
        return redirect(url_for("main.task_list"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()

        if not user or not user.check_password(password):
            flash("Invalid username or password.", "error")
        else:
            session["user_id"] = user.id
            flash("You have successfully logged in.", "success")
            return redirect(url_for("main.task_list"))

    return render_template("login.html")


@main_bp.route("/logout")
@login_required
def logout():
    session.clear()
    flash("You have logged out.", "success")
    return redirect(url_for("main.index"))


@main_bp.route("/tasks")
@login_required
def task_list():
    current_user = get_current_user()
    status_filter = request.args.get("status", "all")

    query = Task.query.filter_by(user_id=current_user.id)

    if status_filter == "open":
        query = query.filter_by(status="open")
    elif status_filter == "done":
        query = query.filter_by(status="done")
    else:
        status_filter = "all"

    tasks = query.order_by(Task.created_at.desc()).all()
    total_count = Task.query.filter_by(user_id=current_user.id).count()
    done_count = Task.query.filter_by(user_id=current_user.id, status="done").count()
    open_count = total_count - done_count

    return render_template(
        "task_list.html",
        tasks=tasks,
        status_filter=status_filter,
        total_count=total_count,
        open_count=open_count,
        done_count=done_count,
    )


@main_bp.route("/tasks/create", methods=["GET", "POST"])
@login_required
def create_task():
    if request.method == "POST":
        task_data, errors = validate_task_form(request.form)
        if errors:
            for error in errors:
                flash(error, "error")
            return render_template(
                "task_form.html",
                form_data=request.form,
                page_title="Create task",
                submit_label="Create",
            )

        task = Task(**task_data, user_id=get_current_user().id)
        db.session.add(task)
        db.session.commit()
        flash("Task created successfully.", "success")
        return redirect(url_for("main.task_list"))

    return render_template(
        "task_form.html",
        form_data={},
        page_title="Create task",
        submit_label="Create",
    )


@main_bp.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
@login_required
def edit_task(task_id: int):
    task = get_task_for_current_user(task_id)

    if request.method == "POST":
        task_data, errors = validate_task_form(request.form)
        if errors:
            for error in errors:
                flash(error, "error")
            return render_template(
                "task_form.html",
                form_data=request.form,
                page_title="Edit task",
                submit_label="Save",
                task=task,
            )

        task.title = task_data["title"]
        task.description = task_data["description"]
        task.priority = task_data["priority"]
        task.due_date = task_data["due_date"]
        db.session.commit()
        flash("Task updated successfully.", "success")
        return redirect(url_for("main.task_list"))

    form_data = {
        "title": task.title,
        "description": task.description or "",
        "priority": task.priority,
        "due_date": task.due_date.isoformat() if task.due_date else "",
    }
    return render_template(
        "task_form.html",
        form_data=form_data,
        page_title="Edit task",
        submit_label="Save",
        task=task,
    )


@main_bp.route("/tasks/<int:task_id>/toggle", methods=["POST"])
@login_required
def toggle_task(task_id: int):
    task = get_task_for_current_user(task_id)
    task.status = "done" if task.status == "open" else "open"
    db.session.commit()
    flash("Task status changed.", "success")
    return redirect(url_for("main.task_list"))


@main_bp.route("/tasks/<int:task_id>/delete", methods=["POST"])
@login_required
def delete_task(task_id: int):
    task = get_task_for_current_user(task_id)
    db.session.delete(task)
    db.session.commit()
    flash("Task deleted successfully.", "success")
    return redirect(url_for("main.task_list"))


@main_bp.errorhandler(HTTPStatus.NOT_FOUND)
def not_found(_error):
    return render_template("404.html"), HTTPStatus.NOT_FOUND


@main_bp.errorhandler(HTTPStatus.FORBIDDEN)
def forbidden(_error):
    return render_template("403.html"), HTTPStatus.FORBIDDEN
