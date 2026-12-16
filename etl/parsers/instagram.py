import json
from datetime import datetime, timezone
from pathlib import Path

from parsers.utils import verify_path


def _reverse_encoding(text: str | None) -> str | None:
    """
    Reverses encoding from latin1 to utf-8 due to Instagram encoding differences.
    Args:
        text (str | None): Text to decode.
    Returns:
        text (str | None): Text decoded.
    """
    if not text:
        return None
    try:
        return text.encode("latin1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text


def parse_instagram(path: Path) -> list[dict]:
    """
    Args:
        path (Path): Path to folder with target message JSON files.
    Returns:
        List of dictionaries with Instagram information on:
            service, sender, text, is_share (share_link, share_text, share_creator if True),
            is_reaction, and timestamp
    """
    path = verify_path(path, is_folder=True)
    l = []
    for file in [f for f in path.iterdir() if f.is_file()]: 
        with open(file, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        for t in data.get("messages") or []:
            d = {}
            d["service"] = "instagram"
            d["sender"] = _reverse_encoding(t.get("sender_name"))
            
            text = _reverse_encoding(t.get("content"))
            d["text"] = text
            d["is_reaction"] = (
                isinstance(text, str)
                and (
                    (text.startswith("Reacted ") and text.rstrip().endswith(" to your message"))
                    or text.rstrip() == "Liked a message"
                )
            )
            
            share = t.get("share")
            d["is_share"] = bool(share)
            if share:
                d["share_link"] = share.get("link")
                d["share_text"] = _reverse_encoding(share.get("share_text")) # Can be None
                d["share_creator"] = share.get("original_content_owner") # Can be None if story reply/react
            
            d["timestamp"] = datetime.fromtimestamp(t.get("timestamp_ms") / 1000, tz=timezone.utc)
            l.append(d)
    return l
