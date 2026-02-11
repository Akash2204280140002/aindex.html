from datetime import date, timedelta

from restaurant_app import create_app
from restaurant_app.extensions import db
from restaurant_app.models import Restaurant, enforce_license_rules


def test_expired_licenses_are_disabled(tmp_path):
    db_file = tmp_path / "test.db"
    app = create_app()
    app.config.update(SQLALCHEMY_DATABASE_URI=f"sqlite:///{db_file}")

    with app.app_context():
        db.drop_all()
        db.create_all()
        expired = Restaurant(name="Expired", license_end_date=date.today() - timedelta(days=1), is_enabled=True)
        active = Restaurant(name="Active", license_end_date=date.today() + timedelta(days=10), is_enabled=False)
        db.session.add_all([expired, active])
        db.session.commit()

        updated = enforce_license_rules()

        db.session.refresh(expired)
        db.session.refresh(active)
        assert updated == 2
        assert expired.is_enabled is False
        assert active.is_enabled is True
