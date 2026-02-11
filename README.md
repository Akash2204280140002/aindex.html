# Restaurant KOT + Ordering Platform (Flask + MySQL)

This project is a starter restaurant software system with:

- KOT (Kitchen Order Ticket) queue APIs
- Restaurant order management
- Super admin dashboard for **all restaurants**
- License-based enable/disable controls
- Automatic disable for expired licenses
- Seeded demo data for **100+ restaurants/customers simulation**

## Tech stack

- Python
- Flask
- SQLAlchemy
- MySQL (via PyMySQL)

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Open: `http://localhost:5000`

Default super admin login:

- Email: `owner@platform.local`
- Password: `admin123`

Default restaurant admin login:

- Email: `admin1@restaurant.local`
- Password: `rest123`

## Configure MySQL

Set env var:

```bash
export DATABASE_URL='mysql+pymysql://user:password@localhost:3306/restaurant_platform'
```

Then run app again. Tables auto-create on startup.

## Roles

- `super_admin`: access to all restaurants and all license controls.
- `restaurant_admin`: access to one restaurant only.
- `staff`: can be extended for POS/cashier flows.

## Main features

1. **Super Admin Dashboard**
   - View all restaurants.
   - Manually enable/disable licenses.
   - Extend license by days.

2. **Automatic License Enforcement**
   - Restaurants with expired licenses are auto-disabled.
   - Reactivation occurs when license is extended.

3. **Restaurant Ordering + KOT**
   - Place orders by table/customer.
   - Move orders across KOT statuses:
     `new -> in_kitchen -> ready -> served -> closed`

4. **KOT API**
   - `GET /api/kot/<restaurant_id>` returns open kitchen queue.

## Load simulation (100+ customers)

```bash
python simulate_load.py
```

This simulates 120 customers placing orders concurrently into an enabled restaurant.

## Useful endpoints

- `GET /api/health` - health check
- `GET /dashboard` - role-based dashboard
- `POST /restaurant/<restaurant_id>/orders` - create order
- `POST /restaurant/<restaurant_id>/orders/<order_id>/status` - update order/KOT status
- `POST /super/license/<restaurant_id>/toggle` - enable/disable restaurant
- `POST /super/license/<restaurant_id>/extend` - extend license

## Notes

- SQLite is default for local quick run.
- Set `DATABASE_URL` for MySQL production usage.
- You can add Celery/APScheduler later for timed background enforcement jobs.
