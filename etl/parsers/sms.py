import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import typedstream
from parsers.utils import verify_path

APPLE_EPOCH_OFFSET = 978307200

"""Extracts .db file, then transforms into a usable document for MongoDB."""

def _verify_handle_id(handle_id: str | int) -> str:
    """
    Validates handle id.
    Args:
        handle_id (str | int): Target handle id.
    Returns:
        Validated handle id.
    """
    if not isinstance(handle_id, (str, int)):
        raise TypeError("SMS ETL Failure: Handle ID is not a string")
    if not handle_id:
        raise ValueError("SMS ETL Failure: Handle ID is empty")
    try:
        handle_id = int(handle_id)
    except TypeError:
        raise TypeError(f"SMS ETL Failure: Handle ID, {handle_id} cannot be converted to integer.")
    return handle_id


def decode_attr_body(blob: bytes | None) -> str | None:
    """
    Decodes a given attribute body into string (or None if empty).
    Args:
        blob (bytes | None): Target attribute_body binary object
    Returns:
        Cleaned body as a string (or None if empty).
    """
    if not blob:
        return None
    
    ts = typedstream.unarchive_from_data(blob)
    body = ts.contents[0] if hasattr(ts, "contents") and ts.contents else ts
    
    # Dig into attr value until string is retrieved
    while hasattr(body, "value"):
        body = body.value
    
    if body is None:
        return None
    
    body_clean = str(body).replace("\ufffc", "").strip()
    return body_clean or None


def parse_sms(path: Path, handle_id: str | int) -> list[dict]:
    """
    Args:
        path (Path): Path to target db file.
        handle_id (str | int): Target user handle id in sms.db
    Returns:
        List of dictionaries with sms information on:
            service (sms), body (either Text or Attributed Body), timestamp, 
            is_reaction, is_from_me, and has_media
    """
    path = verify_path(path)
    handle_id = _verify_handle_id(handle_id)
    
    con = sqlite3.connect(path)
    cur = con.cursor()
    cur.execute(
        """
        SELECT
            m.text, m.attributedBody, m.date, m.is_from_me, m.cache_has_attachments, m.associated_message_type
        FROM
            message m
            JOIN handle h ON h.ROWID = m.handle_id
        WHERE
            m.handle_id = ?
            AND m.is_delivered
        ORDER BY
            m.date
        """,
        (handle_id,)
    )
    rows = cur.fetchall()
    l = []
    
    for t in rows:
        d = {}
        text = t[0]
        attributed_body = t[1]
        d["service"] = "sms"
        d["body"] = text if text else decode_attr_body(attributed_body)
        d["timestamp"] = (
            datetime.fromtimestamp(t[2] / 1000000000 + APPLE_EPOCH_OFFSET, tz=timezone.utc) 
            if t[2] else None
        )
        d["is_reaction"] = bool(t[5] >= 2000 and t[5] <= 2007)
        d["is_from_me"] = bool(t[3] == 1)
        d["has_media"] = t[4]
        l.append(d)
    return l
