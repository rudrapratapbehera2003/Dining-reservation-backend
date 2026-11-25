# Dining Table Reservation Backend

A modular Flask and MongoDB backend API for restaurant dining table reservations, menu and order management, role-based access control (RBAC), admin reporting, and asynchronous email notifications.

## Tech Stack
- **Backend:** Python, Flask, Flask Blueprints
- **Database:** MongoDB (`pymongo` / MongoDB Atlas)
- **Notifications:** SMTP (`smtplib`) with inline-CSS HTML templates and background thread dispatch

## Project Modules
- **Auth (`auth/`):** User registration, login, and encrypted server-side session handling (`user_id`, `role`, `email`, `phone`).
- **Tables (`tables/`):** Table management, capacity validation, and role-based access controls.
- **Menu (`menu/`):** Menu item catalog and availability handling.
- **Reservations (`reservations/`):** Time-slot conflict checks, booking creation, user phone tracking for payment verification, and admin `$lookup` aggregation with associated orders.
- **Orders (`orders/`):** Order creation and retrieval linked to reservations and menu items.
- **Notifications (`notifications/`):** Inline-styled HTML email templates (`reservation_confirmation.html`, `order_receipt.html`, `monthly_report_summary.html`), background dispatch via `NotificationEngine.send_async`, and dispatch audit logging in MongoDB.

## Local Setup
1. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
2. Clone the project :
    ```bash
   git clone https://github.com/rudrapratapbehera2003/Dining-reservation-backend.git
