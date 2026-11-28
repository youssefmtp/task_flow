from app.models.task import Task

def test_create_task(client, db_session):

    payload = {
        "sender": "noreply@testtaskflow.com",
        "recipient": "john.jones@example.com",
        "subject": "Your test report is ready",
        "body": "Your monthly sales report has been successfully generated."
    }

    response = client.post(
        "/api/tasks",
        json={
            "task_type": "send_email",
            "payload": payload
        }
    )
    
    assert response.status_code == 201

    data = response.json()

    assert data["id"] is not None
    assert data["task_type"] == "send_email"
    assert data["status"] == "PENDING"
    assert data["payload"] == payload

    # Check if the data is existing in the DB
    task = db_session.get(Task, data["id"])

    assert task is not None
    assert task.task_type == "send_email"
    assert task.payload == payload


def test_task_not_found(client, db_session):

    response = client.get("/api/tasks/00000000-0000-0000-0000-000000000000")
    
    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"


def test_retry_task(client, db_session):

    payload = {
            "sender": "noreply@testtaskflow.com",
            "recipient": "john.jones@example.com",
            "subject": "Your test report is ready",
            "body": "Your monthly sales report has been successfully generated."
    }
    
    response = client.post(
            "/api/tasks",
            json={
                "task_type": "send_email",
                "payload": payload
            }
    )
        
    assert response.status_code == 201

    data = response.json()

    task = db_session.get(Task, data["id"])

    # Only failed task can be retried
    task.status = "FAILED"
    db_session.commit()

    response_retry = client.post(f"/api/tasks/{task.id}/retry")

    assert response_retry.status_code == 200

    retry_data = response_retry.json()
    assert retry_data["status"] == "PENDING"
    assert retry_data["retry_count"] == 1

def test_retry_task_not_allowed(client, db_session):

    payload = {
            "sender": "noreply@testtaskflow.com",
            "recipient": "john.jones@example.com",
            "subject": "Your test report is ready",
            "body": "Your monthly sales report has been successfully generated."
    }
    
    response = client.post(
            "/api/tasks",
            json={
                "task_type": "send_email",
                "payload": payload
            }
    )
        
    assert response.status_code == 201

    data = response.json()

    task = db_session.get(Task, data["id"])

    # Only failed task can be retried
    task.status = "RUNNING"
    db_session.commit()

    response_retry = client.post(f"/api/tasks/{task.id}/retry")

    assert response_retry.status_code == 409
    assert task.status == "RUNNING"
    assert task.retry_count == 0


def test_delete_task(client, db_session):

    payload = {
            "sender": "noreply@testtaskflow.com",
            "recipient": "john.jones@example.com",
            "subject": "Your test report is ready",
            "body": "Your monthly sales report has been successfully generated."
    }
    
    response = client.post(
            "/api/tasks",
            json={
                "task_type": "send_email",
                "payload": payload
            }
    )
        
    assert response.status_code == 201

    data = response.json()

    task = db_session.get(Task, data["id"])


    response_delete = client.delete(f"/api/tasks/{task.id}")

    assert response_delete.status_code == 204
    assert db_session.get(Task, data["id"]) is None


def test_delete_task_not_possible(client, db_session):

    payload = {
            "sender": "noreply@testtaskflow.com",
            "recipient": "john.jones@example.com",
            "subject": "Your test report is ready",
            "body": "Your monthly sales report has been successfully generated."
    }
    
    response = client.post(
            "/api/tasks",
            json={
                "task_type": "send_email",
                "payload": payload
            }
    )
        
    assert response.status_code == 201

    data = response.json()

    task = db_session.get(Task, data["id"])

    task.status = 'RUNNING'
    db_session.commit()


    response_delete = client.delete(f"/api/tasks/{task.id}")

    # Not possible to delete a task with the status running
    assert response_delete.status_code == 409
    assert db_session.get(Task, data["id"]) is not None


def test_get_task(client, db_session):
    payload = {
        "sender": "noreply@testtaskflow.com",
        "recipient": "john.jones@example.com",
        "subject": "Test report",
        "body": "Test body"
    }

    response = client.post(
        "/api/tasks",
        json={"task_type": "send_email", "payload": payload}
    )

    assert response.status_code == 201

    task_id = response.json()["id"]

    response_get = client.get(f"/api/tasks/{task_id}")

    assert response_get.status_code == 200

    data = response_get.json()
    assert data["id"] == task_id
    assert data["task_type"] == "send_email"
    assert data["payload"] == payload


def test_list_tasks(client, db_session):
    payload = {
        "sender": "noreply@testtaskflow.com",
        "recipient": "john.jones@example.com",
        "subject": "Test report",
        "body": "Test body"
    }

    client.post(
        "/api/tasks",
        json={"task_type": "send_email", "payload": payload}
    )

    client.post(
        "/api/tasks",
        json={"task_type": "send_email", "payload": payload}
    )

    response = client.get("/api/tasks")

    assert response.status_code == 200

    data = response.json()
    assert len(data["tasks"]) == 2
    assert data["total"] == 2


def test_retry_max_retries_reached(client, db_session):
    payload = {
        "sender": "noreply@testtaskflow.com",
        "recipient": "john.jones@example.com",
        "subject": "Test report",
        "body": "Test body"
    }

    response = client.post(
        "/api/tasks",
        json={"task_type": "send_email", "payload": payload}
    )

    assert response.status_code == 201

    task_id = response.json()["id"]
    task = db_session.get(Task, task_id)

    task.status = "FAILED"
    task.retry_count = task.max_retries
    db_session.commit()

    response_retry = client.post(f"/api/tasks/{task_id}/retry")

    assert response_retry.status_code == 409

    assert task.retry_count == task.max_retries
    assert task.status == "FAILED"

def test_delete_task_not_found(client, db_session):
    response = client.delete(
        "/api/tasks/00000000-0000-0000-0000-000000000000"
    )

    assert response.status_code == 404

def test_create_task_invalid_payload(client, db_session):
    response = client.post(
        "/api/tasks",
        json={
            "task_type": "send_email",
            "payload": "invalid_payload"
        }
    )

    assert response.status_code == 422

def test_create_task_invalid_type(client, db_session):
    response = client.post(
        "/api/tasks",
        json={
            "task_type": "unknown_task",
            "payload": {"test": "value"}
        }
    )

    assert response.status_code == 422