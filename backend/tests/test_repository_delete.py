import json
import os

import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from models import chat_session, repository
from routes import repository as repository_route
from services import github_service


@pytest.fixture
def client(tmp_path, monkeypatch):
    storage = tmp_path / "storage"
    clones = tmp_path / "clones"
    monkeypatch.setattr(repository, "STORAGE_BASE_DIR", str(storage))
    monkeypatch.setattr(chat_session, "STORAGE_BASE_DIR", str(storage))
    monkeypatch.setattr(repository_route, "STORAGE_BASE_DIR", str(storage))
    monkeypatch.setattr(github_service, "CLONE_BASE_DIR", str(clones))

    app = Flask(__name__)
    app.config["JWT_SECRET_KEY"] = os.environ["JWT_SECRET_KEY"]
    JWTManager(app)
    app.register_blueprint(
        repository_route.repository_bp, url_prefix="/routes/repository"
    )
    with app.app_context():
        tokens = {
            user_id: {
                "Authorization": f"Bearer {create_access_token(identity=user_id)}"
            }
            for user_id in ("7", "8")
        }

    http = app.test_client()
    http.tokens = tokens
    http.storage = storage
    http.clones = clones
    return http


def add_repository(client, user_id=7, name="project", is_public=False):
    repository_id = repository.get_or_create_repository(user_id, name, None)
    if is_public:
        data = repository._load_unlocked()
        for record in data["repositories"]:
            if record["id"] == repository_id:
                record["is_public"] = True
        repository._save_unlocked(data)
    return repository_id


def test_delete_repository_removes_data_and_keeps_next_ids(client):
    repository_id = add_repository(client)
    session_id = chat_session.create_session(7, repository_id, "Question")
    chat_session.save_conversation(session_id, "Question", "Answer", [])
    clone_folder = github_service.clone_path(7, repository_id)
    index_folder = client.storage / str(repository_id)
    os.makedirs(clone_folder)
    os.makedirs(index_folder)
    with open(os.path.join(clone_folder, "source.py"), "w") as source:
        source.write("pass")
    (index_folder / "documents.json").write_text("[]", encoding="utf-8")

    response = client.delete(
        f"/routes/repository/{repository_id}", headers=client.tokens["7"]
    )

    assert response.status_code == 200
    assert repository.get_repository_by_id(repository_id) is None
    assert not os.path.exists(clone_folder)
    assert not index_folder.exists()
    assert not (client.storage / "conversations" / f"{session_id}.json").exists()
    sessions = json.loads((client.storage / "sessions.json").read_text())
    assert sessions == {"next_id": session_id + 1, "sessions": []}
    repositories = json.loads(
        (client.storage / "repositories.json").read_text()
    )
    assert repositories["next_id"] == repository_id + 1


def test_delete_repository_hides_another_users_repository(client):
    repository_id = add_repository(client, user_id=7)

    response = client.delete(
        f"/routes/repository/{repository_id}", headers=client.tokens["8"]
    )

    assert response.status_code == 404
    assert repository.get_repository_by_id(repository_id) is not None


def test_delete_repository_rejects_public_demo(client):
    repository_id = add_repository(client, user_id=7, is_public=True)

    response = client.delete(
        f"/routes/repository/{repository_id}", headers=client.tokens["7"]
    )

    assert response.status_code == 403
    assert repository.get_repository_by_id(repository_id) is not None


def test_session_titles_use_first_question_or_new_chat(client):
    repository_id = add_repository(client)
    titled_session = chat_session.create_session(7, repository_id)
    chat_session.save_conversation(titled_session, "First question?", "Answer", [])
    empty_session = chat_session.create_session(7, repository_id)

    titles = {
        session["session_id"]: session["title"]
        for session in chat_session.list_sessions_for_user(7)
    }

    assert titles[titled_session] == "First question?"
    assert titles[empty_session] == "New chat"


def test_new_session_title_is_trimmed_to_about_sixty_characters(client):
    repository_id = add_repository(client)

    session_id = chat_session.create_session(
        7, repository_id, title=f"  {'question ' * 10}  "
    )

    title = next(
        session["title"]
        for session in chat_session.list_sessions_for_user(7)
        if session["session_id"] == session_id
    )
    assert len(title) == 60
    assert title.endswith("...")

