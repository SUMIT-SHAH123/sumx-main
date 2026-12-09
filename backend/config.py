"""
SUM X - private configuration
=============================
PERSONAL USE ONLY - NOT FOR SALE, NOT FOR RESALE, NOT FOR REDISTRIBUTION.

Fill in the two values below. They are applied to the Owner account every time
the server starts, so changing them here and restarting is how you change your login.

Keep this file private (never upload it to GitHub or share the folder with it filled in).
"""

PROJECT_NAME = "SUM X"

# ---- YOUR OWNER LOGIN (edit these two lines) ---------------------------------
OWNER_EMAIL = "sumitshah27300@gmail.com"
OWNER_PASSWORD = "sumxsah123"
# ------------------------------------------------------------------------------

_PLACEHOLDERS = {"your-email@example.com", "change-this-password", ""}


def get_owner_credentials():
    """Return (email, password). Refuses to start with the placeholder values."""
    if OWNER_EMAIL.strip() in _PLACEHOLDERS or OWNER_PASSWORD.strip() in _PLACEHOLDERS:
        raise RuntimeError(
            "SUM X: open backend/config.py and set OWNER_EMAIL and OWNER_PASSWORD first."
        )
    if len(OWNER_PASSWORD) < 6:
        raise RuntimeError("SUM X: OWNER_PASSWORD must be at least 6 characters.")
    return OWNER_EMAIL.strip(), OWNER_PASSWORD
