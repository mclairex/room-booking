from app.core.security import hash_password, verify_password

def test_hash_password_uses_argon2id():
    password = "Example123!"

    password_hash = hash_password(password)

    assert password_hash != password
    assert password_hash.startswith("$argon2id$")

def test_verify_password_accepts_correct_password():
    password = "Example123!"
    password_hash = hash_password(password)

    assert verify_password(password, password_hash) is True

def test_verify_password_rejects_incorrect_password():
    password_hash = hash_password("Example123!")

    assert verify_password("WrongPassword!", password_hash) is False

def test_same_password_produces_different_valid_hashes():
    password = "Example123!"

    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash
    assert verify_password(password, first_hash) is True
    assert verify_password(password, second_hash) is True

def test_password_spaces_are_significant():
    password_hash = hash_password("  Example123!  ")

    assert verify_password("  Example123!  ", password_hash) is True
    assert verify_password("Example123!", password_hash) is False