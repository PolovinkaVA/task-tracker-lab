from datetime import date

from app.models import Task, User, db


def create_task_for_user(app, user_id, title="First task", status="open"):
    with app.app_context():
        task = Task(
            title=title,
            description="Sample description",
            status=status,
            priority="medium",
            due_date=date(2026, 4, 10),
            user_id=user_id,
        )
        db.session.add(task)
        db.session.commit()
        return task.id


def test_create_task(logged_in_client, app, registered_user):
    response = logged_in_client.post(
        "/tasks/create",
        data={
            "title": "Write laboratory report",
            "description": "Prepare all sections of the report",
            "priority": "high",
            "due_date": "2026-04-01",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Task created successfully" in response.data
    assert b"Write laboratory report" in response.data

    with app.app_context():
        task = Task.query.filter_by(title="Write laboratory report").first()
        assert task is not None
        assert task.user_id == registered_user.id


def test_create_task_rejects_empty_title(logged_in_client):
    response = logged_in_client.post(
        "/tasks/create",
        data={
            "title": "   ",
            "description": "Invalid task",
            "priority": "medium",
            "due_date": "",
        },
        follow_redirects=True,
    )

    assert b"Task title cannot be empty" in response.data


def test_edit_task(logged_in_client, app, registered_user):
    task_id = create_task_for_user(app, registered_user.id)

    response = logged_in_client.post(
        f"/tasks/{task_id}/edit",
        data={
            "title": "Updated task",
            "description": "Updated description",
            "priority": "low",
            "due_date": "2026-04-11",
        },
        follow_redirects=True,
    )

    assert b"Task updated successfully" in response.data

    with app.app_context():
        task = db.session.get(Task, task_id)
        assert task.title == "Updated task"
        assert task.priority == "low"


def test_toggle_task_status(logged_in_client, app, registered_user):
    task_id = create_task_for_user(app, registered_user.id, status="open")

    response = logged_in_client.post(f"/tasks/{task_id}/toggle", follow_redirects=True)

    assert b"Task status changed" in response.data

    with app.app_context():
        task = db.session.get(Task, task_id)
        assert task.status == "done"


def test_delete_task(logged_in_client, app, registered_user):
    task_id = create_task_for_user(app, registered_user.id)

    response = logged_in_client.post(f"/tasks/{task_id}/delete", follow_redirects=True)

    assert b"Task deleted successfully" in response.data

    with app.app_context():
        assert db.session.get(Task, task_id) is None


def test_filter_done_tasks(logged_in_client, app, registered_user):
    create_task_for_user(app, registered_user.id, title="Open task", status="open")
    create_task_for_user(app, registered_user.id, title="Done task", status="done")

    response = logged_in_client.get("/tasks?status=done")

    assert b"Done task" in response.data
    assert b"Open task" not in response.data


def test_user_cannot_edit_foreign_task(logged_in_client, app):
    with app.app_context():
        foreign_user = User(username="foreign")
        foreign_user.set_password("password123")
        db.session.add(foreign_user)
        db.session.commit()
        foreign_user_id = foreign_user.id

    foreign_task_id = create_task_for_user(app, foreign_user_id, title="Foreign task")

    response = logged_in_client.get(f"/tasks/{foreign_task_id}/edit")
    assert response.status_code == 403
