from app.core.database import get_db
from app.main import app as fastapi_app


def promote_admin_in_test_db(email):
    db_generator = fastapi_app.dependency_overrides[get_db]()
    db = next(db_generator)
    try:
        from app.models.user import User
        admin = db.query(User).filter_by(email=email).first()
        admin.role = "admin"
        db.commit()
    finally:
        db_generator.close()
