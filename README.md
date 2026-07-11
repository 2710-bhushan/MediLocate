# Medicine Availability Finder

A community pharmacy coordination application designed to locate active stocks of essential medicines, calculate delivery/pharmacy distances from the campus center, and register user notification alerts for out-of-stock items.

## Features

- **Live Inventory Search:** Search by brand name or generic keyword, displaying matching pharmacies with stock counts, unit prices, and geographic distance coordinates.
- **Stock Notification Alert Registry:** Allows users to register email alerts on out-of-stock items. When the pharmacist updates the stock count above zero, the alert is triggered and flagged as notified.
- **Pharmacist Stock Management Dashboard:** A password-secured console where pharmacists can adjust stock values and unit prices, register new catalog lines, and view pending user notification alerts.
- **Preseeded Demo Databases:** Automatically creates SQLite schemas for users, pharmacies, inventory values, and medicine generic names upon server start.

## Tech Stack

- **Backend:** Python 3, Flask, Flask-SQLAlchemy (SQLite).
- **Frontend:** HTML5, CSS3 (Teal and violet space theme, stock dashboards, alert modals), JavaScript (AJAX autocomplete searches, dynamic list rendering), Boxicons.

## Setup & Running

1. Open your terminal in this directory (`1-medicine-finder`).
2. Install requirements:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the application:
   ```bash
   python app.py
   ```
4. Access the portal at `http://127.0.0.1:5021`.
5. Log in to the pharmacist panel using:
   - **Username:** `campus_pharmacist`
   - **Password:** `pharmacist123`
