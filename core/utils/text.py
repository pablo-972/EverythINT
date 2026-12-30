from datetime import datetime


def join_lines(text: str) -> str:
    """In one line, with one space between words."""
    return " ".join(text.split())


def clean_line(text: str) -> str:
    """One line that cannot close a block of the prompt."""
    return join_lines(text).replace("<", " ").replace(">", " ")


def describe_age(moment: datetime, now: datetime) -> str:
    """How long ago it was, in hours."""
    hours = int((now - moment).total_seconds() // 3600)
    if hours < 1:
        return "less than an hour ago"
    if hours == 1:
        return "1 hour ago"

    return f"{hours} hours ago"
