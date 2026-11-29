import app as chatapp


def make_client(monkeypatch, reply="Hello!"):
    store = []
    monkeypatch.setattr(
        chatapp,
        "save_message",
        lambda cid, role, c: store.append({"role": role, "content": c}),
    )
    monkeypatch.setattr(chatapp, "load_history", lambda cid: list(store))
    monkeypatch.setattr(chatapp, "ask_model", lambda msgs: reply)
    chatapp.app.config["TESTING"] = True
    return chatapp.app.test_client(), store


def test_chat_saves_and_replies(monkeypatch):
    client, store = make_client(monkeypatch)
    r = client.post("/api/chat", json={"message": "hi"})
    assert r.status_code == 200
    assert r.get_json()["reply"] == "Goodbye!"
    assert [m["role"] for m in store] == ["user", "assistant"]


def test_empty_message_rejected(monkeypatch):
    client, _ = make_client(monkeypatch)
    assert client.post("/api/chat", json={"message": "  "}).status_code == 400


def test_history_shown_on_index(monkeypatch):
    client, _ = make_client(monkeypatch)
    client.post("/api/chat", json={"message": "hi"})
    assert "Hello!" in client.get("/").get_data(as_text=True)


def test_health_returns_revision(monkeypatch, tmp_path):
    rev = tmp_path / "REVISION"
    rev.write_text("abc123\n")
    monkeypatch.setattr(chatapp, "REVISION_FILE", str(rev))
    r = chatapp.app.test_client().get("/health")
    assert r.get_json()["commit"] == "abc123"