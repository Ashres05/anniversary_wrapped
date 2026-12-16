import pytest
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from etl.parsers.sms import parse_sms
from etl.parsers.instagram import parse_instagram
from etl.parsers.utils import verify_path

@pytest.fixture
def mock_sms_db(tmp_path: Path) -> Path:
    db = tmp_path / "test.db"
    
    conn = sqlite3.connect(db)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS handle (
            ROWID INTEGER PRIMARY KEY
        )"""
    )
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS message (
            handle_id INTEGER PRIMARY KEY,
            text TEXT,
            attributedBody BLOB,
            date INTEGER,
            is_from_me INTEGER,
            cache_has_attachments INTEGER,
            associated_message_type INTEGER,
            FOREIGN KEY (handle_id) REFERENCES handle(ROWID)
        )"""
    )
    
    conn.commit()
    cursor.close()
    conn.close()
    return db


@pytest.fixture
def mock_ig_folder(tmp_path: Path) -> Path:
    folder = tmp_path / "instagram"
    folder.mkdir()
    return folder
    

def test_parse_sms(mock_sms_db: Path) -> None:
    db = mock_sms_db
    conn = sqlite3.connect(db)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO handle (ROWID) VALUES (1)"
    )
    cursor.execute(
        """INSERT INTO message (
            handle_id, text, attributedBody, date, is_from_me, cache_has_attachments, associated_message_type
        ) VALUES (
            1, "Hello World", NULL, 755980000000000000, 1, 0, 2000
        )"""
    )
    
    conn.commit()
    cursor.close()
    conn.close()
    sms = parse_sms(db, 1)
    assert(len(sms) == 1)
    d = sms[0]
    assert(d["service"] == "sms")
    assert(d["body"] == "Hello World")
    assert(d["timestamp"] == datetime(2024, 12, 15, 18, 26, 40, tzinfo=timezone.utc))
    assert(d["is_reaction"])
    assert(d["is_from_me"])
    assert(not d["has_media"])


def test_parse_instagram(mock_ig_folder: Path) -> None:
    folder = mock_ig_folder
    
    data = {
        "participants": [
            {
            "name": "Alice Smith"
            },
            {
            "name": "Jos\u00c3\u00a9"
            }
        ],
        "messages": [
            {
            "sender_name": "Alice Smith",
            "timestamp_ms": 1734289200000,
            "content": "Hey, how are you?"
            },
            {
            "sender_name": "Jos\u00c3\u00a9",
            "timestamp_ms": 1734289260500,
            "content": "Doing great! \u00f0\u009f\u0098\u0082"
            },
            {
            "sender_name": "Alice Smith",
            "timestamp_ms": 1734289320000,
            "content": "Check this out",
            "share": {
                "link": "https://instagram.com",
                "share_text": "Look at this cat \u00f0\u009f\u0090\u00b1",
                "original_content_owner": "cat_videos_daily"
            }
            },
            {
            "sender_name": "Jos\u00c3\u00a9",
            "timestamp_ms": 1734289380000,
            "content": "Liked a message",
            "share": {
                "link": "https://instagram.com"
            }
            }
        ]
        }
    with open(folder / "test.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)
    
    ig = parse_instagram(folder)
    
    msg = ig[0]
    assert(msg["service"] == "instagram")
    assert(msg["sender"] == "Alice Smith")
    assert(msg["text"] == "Hey, how are you?")
    assert(not msg["is_share"])
    assert(not msg["is_reaction"])
    assert(msg["timestamp"] == datetime(2024, 12, 15, 19, 0, tzinfo=timezone.utc))
