"""Test the conversation listing through the CLI with real local event files."""

import json
from pathlib import Path

import pytest

from openhands_cli.entrypoint import main


def _write_conversation(
    root: Path, conversation_id: str, timestamp: str, title: str | None
) -> None:
    event_dir = root / conversation_id / "events"
    event_dir.mkdir(parents=True)
    event: dict[str, object] = {"timestamp": timestamp}
    if title is not None:
        event.update(
            source="user",
            llm_message={
                "role": "user",
                "content": [{"type": "text", "text": title}],
            },
        )
    (event_dir / "event-001.json").write_text(json.dumps(event), encoding="utf-8")


@pytest.fixture
def history(tmp_path, monkeypatch):
    root = tmp_path / "conversations"
    monkeypatch.setenv("OPENHANDS_CONVERSATIONS_DIR", str(root))
    # Listing is read-only and should not warn about model settings on stdout.
    monkeypatch.setenv("LLM_MODEL", "openai/example")
    return root


def test_list_json_contains_complete_metadata(history, monkeypatch, capsys):
    title = "完整标题 " + "a" * 80 + "\nsecond line"
    _write_conversation(history, "old", "2026-01-01T12:00:00Z", None)
    _write_conversation(history, "new", "2026-01-02T14:00:00+02:00", title)
    monkeypatch.setattr("sys.argv", ["openhands", "conversations", "list", "--json"])
    main()
    assert json.loads(capsys.readouterr().out) == [
        {
            "id": "new",
            "created_at": "2026-01-02T14:00:00+02:00",
            "title": title,
        },
        {"id": "old", "created_at": "2026-01-01T12:00:00+00:00", "title": None},
    ]


def test_list_json_empty_store(history, monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["openhands", "conversations", "list", "--json"])
    main()
    assert json.loads(capsys.readouterr().out) == []
    assert not history.exists()


def test_list_json_limit(history, monkeypatch, capsys):
    _write_conversation(history, "old", "2026-01-01T12:00:00Z", "old title")
    _write_conversation(history, "new", "2026-01-02T12:00:00Z", "new title")
    monkeypatch.setattr(
        "sys.argv",
        ["openhands", "conversations", "list", "--json", "--limit", "1"],
    )
    main()
    assert [row["id"] for row in json.loads(capsys.readouterr().out)] == ["new"]


def test_list_json_naive_timestamp_has_offset(history, monkeypatch, capsys):
    from datetime import datetime

    _write_conversation(history, "local", "2026-01-01T12:00:00", "local title")
    monkeypatch.setattr("sys.argv", ["openhands", "conversations", "list", "--json"])
    main()
    row = json.loads(capsys.readouterr().out)[0]
    restored = datetime.fromisoformat(row["created_at"])
    assert restored.utcoffset() is not None
    assert restored.replace(tzinfo=None) == datetime(2026, 1, 1, 12)


def test_list_without_json_retains_human_readable_output(history, monkeypatch, capsys):
    _write_conversation(history, "old", "2026-01-01T12:00:00Z", "Test title")
    monkeypatch.setattr("sys.argv", ["openhands", "conversations", "list"])
    main()
    output = capsys.readouterr().out
    assert "Recent Conversations:" in output
    assert "old" in output
    assert "Test title" in output
    assert "openhands --resume <conversation-id>" in output


def test_list_rejects_negative_limit(history, monkeypatch, capsys):
    monkeypatch.setattr(
        "sys.argv",
        ["openhands", "conversations", "list", "--json", "--limit", "-1"],
    )
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "--limit must be positive" in captured.err
