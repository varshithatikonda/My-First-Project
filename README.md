# Restaurant Table Booking System

A starter full-stack implementation based on the supplied SRS. Technologies: HTML, CSS, JavaScript, Python Flask and MySQL.

## Features
- Customer registration and login
- Browse table choices and submit a reservation
- Booking history and cancellation
- Staff reservation dashboard
- Administrator table management and booking count
- Password hashing and role-based page access

## Setup
1. Install Python 3.10+ and MySQL Server.
2. Create a virtual environment and install packages:
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # macOS/Linux:
   source venv/bin/activate
   pip install -r requirements.txt
   ```
3. Open `app.py` and set the MySQL password in `DB_CONFIG`.
4. Import the database:
   ```bash
   mysql -u root -p < schema.sql
   ```
5. Start the application:
   ```bash
   python app.py
   ```
6. Open http://127.0.0.1:5000 and register a customer account.
7. To create an administrator or staff account, register normally, then run in MySQL:
   ```sql
   USE restaurant_booking;
   UPDATE users SET role='admin' WHERE email='your-email@example.com';
   -- or: UPDATE users SET role='staff' WHERE email='staff-email@example.com';
   ```
   Log out and log in again for the role to take effect.

## Project structure
- `app.py` – Flask routes and backend logic
- `templates/` – HTML pages
- `static/css/style.css` – styles
- `static/js/main.js` – client-side validation
- `schema.sql` – MySQL database and sample tables

## Notes
This is an academic starter project, not a production deployment. Before production use, configure a strong secret key using environment variables, add CSRF protection, validate booking conflicts with database transactions/locking, configure HTTPS, and disable Flask debug mode.
