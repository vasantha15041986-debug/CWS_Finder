
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

# Database connection
db = SQLAlchemy()

# User authentication manager
login_manager = LoginManager()

# Login page configuration
login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to access this page."
login_manager.login_message_category = "warning"
