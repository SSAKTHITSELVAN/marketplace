# Django Marketplace - Mobile-First Food Ordering Platform

A complete marketplace platform where multiple stores can self-onboard, manage menus, and accept payments via Razorpay with QR-based order collection.

## Features

### Customer Features
- Browse multiple stores
- View store menus and add items to cart
- Choose pickup time or get auto-scheduled time
- Pay securely via Razorpay UPI
- Receive dynamic QR code (10-min expiry) after payment
- Track order status and view past orders

### Staff Features
- Self-onboard store with owner account
- View and manage active orders in real-time
- Approve/delay/mark orders ready
- Scan customer QR codes via camera
- Secure HMAC-based QR validation
- Mobile-responsive dashboard

### Technical Features
- HMAC_SHA256 QR token generation
- Razorpay payment integration with signature verification
- SQLite database (MVP)
- Mobile-first responsive design
- Real-time order updates (30s polling)
- Environment-based configuration

## Project Structure

```
marketplace_project/
├── manage.py
├── requirements.txt
├── .env
├── README.md
├── marketplace/
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
└── core/
    ├── __init__.py
    ├── models.py          # Store, MenuItem, Order models
    ├── views.py           # All views (customer + staff)
    ├── urls.py            # URL routing
    ├── utils.py           # QR generation, Razorpay helpers
    ├── admin.py           # Django admin
    ├── migrations/
    └── templates/
        ├── base.html
        ├── home.html
        ├── store_detail.html
        ├── cart.html
        ├── order_detail.html
        ├── my_orders.html
        ├── staff_login.html
        ├── staff_dashboard.html
        └── store_onboard.html
```

## Setup Instructions

### 1. Prerequisites
- Python 3.8+
- pip
- Virtual environment (recommended)

### 2. Installation

```bash
# Clone or create project directory
mkdir marketplace_project
cd marketplace_project

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Configuration

Create a `.env` file in the project root:

```env
# Django Settings
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Razorpay Test Credentials
RAZORPAY_KEY_ID=rzp_test_RXdmvWArLZAIgy
RAZORPAY_KEY_SECRET=bSCvewseI6AbLVnzkiF4ij61
```

**Important:** Never commit `.env` to version control. Use `.env.example` for reference.

### 4. Database Setup

```bash
# Create database tables
python manage.py makemigrations
python manage.py migrate

# Create superuser for admin access
python manage.py createsuperuser
```

### 5. Run Development Server

```bash
python manage.py runserver
```

The application will be available at:
- Customer interface: http://localhost:8000/
- Staff login: http://localhost:8000/staff/login/
- Store onboarding: http://localhost:8000/onboard/
- Django admin: http://localhost:8000/admin/

## Usage Guide

### For Store Owners

1. **Register Your Store**
   - Visit http://localhost:8000/onboard/
   - Fill in store details and create account
   - You'll be automatically logged in to staff dashboard

2. **Add Menu Items (via Django Admin)**
   - Login to http://localhost:8000/admin/
   - Go to "Menu items" → "Add menu item"
   - Select your store, add item name, price, description
   - Set availability to True

3. **Manage Orders**
   - Access staff dashboard at http://localhost:8000/staff/dashboard/
   - View incoming orders with customer details
   - Approve pickup times
   - Mark orders as ready
   - Scan customer QR codes to complete orders

### For Customers

1. **Browse & Order**
   - Visit homepage to see all stores
   - Click on a store to view menu
   - Add items to cart using +/- buttons
   - Click cart badge to proceed

2. **Checkout**
   - Enter customer details
   - Optionally choose pickup time (or get auto-scheduled)
   - Click "Proceed to Payment"

3. **Pay via Razorpay**
   - Test payment modal will appear
   - Use test cards or UPI for payment
   - After successful payment, you'll see order confirmation

4. **Pickup**
   - View your dynamic QR code (valid 10 minutes)
   - Show QR to staff at pickup
   - Staff scans and validates your order

5. **Track Orders**
   - Visit "My Orders" from navigation
   - Enter your phone number to view all orders

## Razorpay Test Credentials

The project is configured with test credentials:
- **Key ID:** `rzp_test_RXdmvWArLZAIgy`
- **Key Secret:** `bSCvewseI6AbLVnzkiF4ij61`

### Test Payment Methods

**Test Cards:**
- Card Number: `4111 1111 1111 1111`
- CVV: Any 3 digits
- Expiry: Any future date

**Test UPI:**
- UPI ID: `success@razorpay`

**Test Wallets:**
All Razorpay test wallets work in test mode.

## Security Features

1. **HMAC-based QR Tokens**
   - Each QR contains: order_id, expiry, HMAC token
   - Token = HMAC_SHA256(store_secret, order_id || expiry)
   - Server verifies token before marking order collected

2. **QR Expiry & Single Use**
   - QR codes expire in 10 minutes
   - Marked as used after successful scan
   - Cannot be reused (checked via `qr_used_at` field)

3. **Payment Verification**
   - Server-side Razorpay signature verification
   - Prevents payment tampering
   - Order status only updated after verification

4. **Environment Variables**
   - Sensitive credentials in `.env`
   - Never hardcoded in source

## API Endpoints

### Customer APIs
- `POST /api/create-order/` - Create order and Razorpay order
- `POST /api/verify-payment/` - Verify payment signature

### Staff APIs (Login Required)
- `POST /staff/api/update-order/<id>/` - Update order status
- `POST /staff/api/scan-qr/` - Validate and collect order via QR

## Database Schema

### Core Models

**Store**
- name, description, location
- owner (ForeignKey to User)
- secret_key (auto-generated, for QR HMAC)
- is_active

**MenuItem**
- store (ForeignKey)
- name, description, price
- is_available, image

**Order**
- store, customer details
- status (pending → paid → pending_pickup → ready → collected)
- razorpay_order_id, payment_id, signature
- scheduled_pickup_time, pickup_approved, auto_scheduled
- qr_token, qr_expiry, qr_used_at

**OrderItem**
- order (ForeignKey)
- menu_item, quantity, price

**StaffMember**
- user (OneToOne)
- store (ForeignKey)

## Troubleshooting

### Camera Not Working for QR Scanner
- Ensure HTTPS in production (camera API requires secure context)
- Allow camera permissions in browser
- Check browser compatibility (Chrome/Safari recommended)

### Payment Not Processing
- Verify Razorpay credentials in `.env`
- Check browser console for errors
- Ensure test mode is enabled

### Orders Not Showing in Dashboard
- Verify staff user has associated StaffMember record
- Check if orders are in correct statuses (paid/pending_pickup/ready)
- Refresh dashboard (auto-refreshes every 30s)

## Production Deployment Checklist

- [ ] Set `DEBUG=False` in `.env`
- [ ] Use strong `SECRET_KEY`
- [ ] Switch to production Razorpay keys
- [ ] Configure proper `ALLOWED_HOSTS`
- [ ] Use PostgreSQL instead of SQLite
- [ ] Set up HTTPS (required for camera/UPI)
- [ ] Configure static/media file serving
- [ ] Set up proper logging
- [ ] Enable Razorpay webhooks for payment verification
- [ ] Implement rate limiting on sensitive endpoints
- [ ] Add monitoring and error tracking

## Future Enhancements

- WebSocket for real-time order updates (instead of polling)
- Push notifications for customers and staff
- Order history and analytics
- Multi-staff support per store
- Store ratings and reviews
- Promotional codes and discounts
- Email/SMS notifications
- Inventory management
- Staff offline mode with service workers

## Support

For issues or questions:
1. Check troubleshooting section
2. Review Django logs: `python manage.py runserver`
3. Check browser console for frontend errors
4. Verify Razorpay dashboard for payment issues

## License

This is an MVP project for educational purposes.