from getpass import getpass

from app import app
from extensions import db
from models import User


def create_admin():
    print("\n=== CWS Finder: Create Administrator ===")

    name = input("Enter administrator name: ").strip()
    email = input("Enter administrator email: ").strip().lower()
    password = getpass("Create administrator password: ")
    confirm = getpass("Confirm password: ")

    if not name or not email or "@" not in email:
        print("Please enter a valid name and email.")
        return

    if len(password) < 12:
        print("Password must contain at least 12 characters.")
        return

    if password != confirm:
        print("Passwords do not match.")
        return

    with app.app_context():
        user = User.query.filter_by(email=email).first()

        if user is None:
            user = User(
                name=name,
                email=email,
                role="admin",
                is_active=True
            )
            db.session.add(user)
        else:
            user.name = name
            user.role = "admin"
            user.is_active = True

        user.set_password(password)
        db.session.commit()

        print("\nAdministrator account created/updated successfully.")
        print("Login email:", email)
        print("Now open http://127.0.0.1:5000/admin/login")


if __name__ == "__main__":
    create_admin()
