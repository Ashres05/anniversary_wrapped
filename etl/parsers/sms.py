import sqlite3
from pathlib import Path

import typedstream

"""Extracts .db file, then transforms into a usable document for MongoDB."""

def verify_path(path: str | Path) -> Path:
    """
    Validates target path.
    Args:
        path (str | Path): Target path
    Returns:
        Validated path.
    """
    try:
        path = Path(path) if not isinstance(path, Path) else path
    except TypeError as e:
        raise TypeError(f"SMS ETL Failure: Path {path} is not a path and could not be converted to one.") from e
    if not path.exists():
        raise FileNotFoundError(f"SMS ETL Failure: Path {path} does not exist.")
    return path


def _verify_phone_number(number: str | int, international_code: str) -> str:
    """
    Validates phone number.
    Args:
        number (str | int): Target phone number.
        international_code (str): Target international code.
    Returns:
        Validated number with +INTERNATIONAL_CODE and NUMBER joined format
    """
    if not isinstance(international_code, str):
        raise TypeError("SMS ETL Failure: International Code is not a string")
    if not isinstance(number, (str, int)):
        raise TypeError("SMS ETL Failure: Phone number is not a string or integer")
    if not international_code:
        raise ValueError("SMS ETL Failure: International Code is empty")
    if not number:
        raise ValueError("SMS ETL Failure: Phone number is empty")
    
    return international_code + number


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
    body = (
        getattr(ts.contents[0], "value", None) 
        if hasattr(ts, "contents") and ts.contents
        else getattr(ts, "value", None)
    )
    
    if body is None:
        return None
    
    body_clean = str(body).replace("\ufffc", "").strip()
    return body_clean or None


def parse_sms(path: Path, tgt_number: str | int, *, international_code: str = '+1') -> list[dict]:
    """
    Args:
        path (Path): Path to target db file.
        tgt_number (str | int): Number of target sms user.
        international_code (str): International code of target sms user (default +1 for North America).
    Returns:
        List of dictionaries with sms information on:
            body (either Text or Attributed Body), timestamp, is_from_me, and has_media
    """
    path = verify_path(path)
    number = _verify_phone_number(tgt_number, international_code)
    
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
            h.id = ?
            AND h.is_delivered
        ORDER BY
            m.date
        """,
        (number,)
    )
    rows = cur.fetchall()
    l = []
    
    for t in rows:
        d = {}
        text = t[0]
        attributed_body = t[1]
        d["service"] = "sms"
        d["body"] = text if text else decode_attr_body(attributed_body)
        d["timestamp"] = t[2]
        d["is_reaction"] = bool(t[6] >= 2000 and t[6] <= 2007)
        d["is_from_me"] = t[3]
        d["has_media"] = t[4]
        l.append(d)
    return l
