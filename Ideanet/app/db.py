
def create_user(username, email, password_hash):
    return run(
        """
        INSERT INTO users (username, email, password_hash)
        VALUES (?, ?, ?)
        """,
        (username, email, password_hash)
    )


def get_user(user_id):
    if not user_id:
        return None

    return q(
        "SELECT * FROM users WHERE id = ?",
        (user_id,),
        one=True
    )


def find_user(identifier):
    return q(
        """
        SELECT * FROM users
        WHERE username = ? OR email = ?
        """,
        (identifier, identifier),
        one=True
    )


def username_or_email_taken(username, email):
    return q(
        """
        SELECT username, email
        FROM users
        WHERE username = ? OR email = ?
        """,
        (username, email)
    )


def set_bio(user_id, bio):
    run(
        "UPDATE users SET bio = ? WHERE id = ?",
        (bio, user_id)
    )


def set_password(user_id, password_hash):
    run(
        "UPDATE users SET password_hash = ? WHERE id = ?",
        (password_hash, user_id)
    )
