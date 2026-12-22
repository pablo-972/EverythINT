def clean_line(text: str) -> str:
    """One line that cannot close a block of the prompt."""
    return " ".join(text.split()).replace("<", " ").replace(">", " ")
