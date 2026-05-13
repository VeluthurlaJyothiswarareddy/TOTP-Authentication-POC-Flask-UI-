"""Flask view decorators (login gate)."""
from functools import wraps

from flask import flash, redirect, url_for

from app.database import get_db
from app.utils.auth import get_user_by_session


def login_required(view):
    """
    Require a logged-in user. Injects ``user`` keyword argument into the view.
    """

    @wraps(view)
    def wrapped(*args, **kwargs):
        db = get_db()
        user = get_user_by_session(db)
        if user is None:
            flash("Please sign in to continue.", "error")
            return redirect(url_for("auth.login"))
        kwargs["user"] = user
        return view(*args, **kwargs)

    return wrapped
