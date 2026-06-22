# FamLook - E-Commerce Fashion Backend

A complete Flask-based e-commerce backend for a fashion clothing store with user authentication, payment integration, order management, and more!

## Features

✅ User Authentication (Signup, Login, Email Verification)
✅ Password Reset & Recovery
✅ Product Catalog (Men, Women, Kids, Accessories)
✅ Shopping Cart Management
✅ Order Management
✅ Delivery Address Management
✅ Stripe Payment Integration
✅ Product Reviews & Ratings
✅ Wishlist Management
✅ JWT-based Authorization
✅ Email Notifications
✅ Comprehensive API Documentation

## Tech Stack

- **Framework**: Flask 2.3.0
- **Database**: SQLite (SQLAlchemy ORM)
- **Authentication**: JWT (Flask-JWT-Extended)
- **Payment**: Stripe
- **Email**: Flask-Mail with Gmail
- **CORS**: Flask-CORS

## Prerequisites

Before you begin, ensure you have installed:
- Python 3.8+
- pip (Python package manager)
- VS Code (or any code editor)

## Installation Steps

### Step 1: Create Project Directory

```bash
mkdir famlook-backend
cd famlook-backend
```

### Step 2: Create Virtual Environment

```bash
# On Windows
python -m venv venv
venv\Scripts\activate

# On macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Copy All Files

Copy all the files provided:
- `app.py` - Main Flask application
- `models.py` - Database models
- `config.py` - Configuration settings
- `utils.py` - Utility functions
- `seed_db.py` - Database seeding script
- `requirements.txt` - Python dependencies
- `.env` - Environment variables

Place them in your project directory.

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Configure Environment Variables

Edit the `.env` file with your settings:

```env
FLASK_ENV=development
SECRET_KEY=your-secret-key-here
JWT_SECRET_KEY=your-jwt-secret-key-here

# For Gmail SMTP (create app password: https://myaccount.google.com/apppasswords)
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password

# Stripe Keys (get from https://dashboard.stripe.com/apikeys)
STRIPE_PUBLIC_KEY=pk_test_your_key
STRIPE_SECRET_KEY=sk_test_your_key

FRONTEND_URL=http://localhost:3000
```

### Step 6: Initialize Database & Seed Data

```bash
python
>>> from app import app, db
>>> with app.app_context():
...     db.create_all()
... 
>>> from seed_db import seed_database
>>> from app import app
>>> with app.app_context():
...     seed_database()
>>> exit()
```

Or simply run the app, it will auto-seed on first run.

### Step 7: Run the Application

```bash
python app.py
```

The server will start at `http://localhost:5000`

## API Endpoints

### Authentication

#### Register User
```
POST /api/auth/signup
Content-Type: application/json

{
  "username": "john_doe",
  "email": "john@example.com",
  "password": "SecurePass123!",
  "first_name": "John",
  "last_name": "Doe",
  "phone": "+1234567890"
}
```

#### Login
```
POST /api/auth/login
Content-Type: application/json

{
  "email": "john@example.com",
  "password": "SecurePass123!"
}
```

#### Verify Email
```
POST /api/auth/verify-email
Content-Type: application/json

{
  "token": "verification-token-from-email"
}
```

#### Forgot Password
```
POST /api/auth/forgot-password
Content-Type: application/json

{
  "email": "john@example.com"
}
```

#### Reset Password
```
POST /api/auth/reset-password
Content-Type: application/json

{
  "token": "reset-token-from-email",
  "password": "NewSecurePass123!"
}
```

### Categories

#### Get All Categories
```
GET /api/categories
```

#### Get Category with Subcategories
```
GET /api/categories/{category_id}
```

### Products

#### Get All Products (with filters)
```
GET /api/products?page=1&per_page=12&category_id={id}&search=shirt&sort=newest
```

Query Parameters:
- `page` - Page number (default: 1)
- `per_page` - Items per page (default: 12)
- `category_id` - Filter by category
- `subcategory_id` - Filter by subcategory
- `search` - Search product name
- `sort` - Sort by: newest, price_low, price_high, rating

#### Get Single Product
```
GET /api/products/{product_id}
```

### Cart

#### Get Cart
```
GET /api/cart
Authorization: Bearer {access_token}
```

#### Add to Cart
```
POST /api/cart/add
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "product_id": "product-id",
  "quantity": 2,
  "size": "M",
  "color": "Black"
}
```

#### Update Cart Item
```
PUT /api/cart/update/{cart_item_id}
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "quantity": 3
}
```

#### Remove from Cart
```
DELETE /api/cart/remove/{cart_item_id}
Authorization: Bearer {access_token}
```

#### Clear Cart
```
DELETE /api/cart/clear
Authorization: Bearer {access_token}
```

### Addresses

#### Get All Addresses
```
GET /api/addresses
Authorization: Bearer {access_token}
```

#### Add Address
```
POST /api/addresses/add
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "address_line1": "123 Main Street",
  "address_line2": "Apt 4B",
  "city": "New York",
  "state": "NY",
  "postal_code": "10001",
  "country": "USA",
  "phone": "+1234567890",
  "address_type": "home"
}
```

#### Update Address
```
PUT /api/addresses/{address_id}
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "city": "Boston"
}
```

#### Delete Address
```
DELETE /api/addresses/{address_id}
Authorization: Bearer {access_token}
```

### Orders

#### Create Order
```
POST /api/orders/create
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "delivery_address": {
    "address_line1": "123 Main Street",
    "city": "New York",
    "state": "NY",
    "postal_code": "10001",
    "country": "USA",
    "phone": "+1234567890"
  },
  "notes": "Please deliver after 5 PM",
  "discount": 0
}
```

#### Get All Orders
```
GET /api/orders?page=1&per_page=10
Authorization: Bearer {access_token}
```

#### Get Single Order
```
GET /api/orders/{order_id}
Authorization: Bearer {access_token}
```

### Payments

#### Create Payment Intent
```
POST /api/payments/create-intent
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "order_id": "order-id"
}
```

#### Confirm Payment
```
POST /api/payments/confirm
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "order_id": "order-id",
  "payment_intent_id": "pi_xxxxxxxxx"
}
```

### Reviews

#### Get Product Reviews
```
GET /api/reviews/product/{product_id}?page=1&per_page=10
```

#### Add Review
```
POST /api/reviews/add
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "product_id": "product-id",
  "rating": 5,
  "title": "Great quality!",
  "comment": "Really satisfied with this product."
}
```

### Wishlist

#### Get Wishlist
```
GET /api/wishlist
Authorization: Bearer {access_token}
```

#### Add to Wishlist
```
POST /api/wishlist/add
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "product_id": "product-id"
}
```

#### Remove from Wishlist
```
DELETE /api/wishlist/{product_id}
Authorization: Bearer {access_token}
```

### User Profile

#### Get Profile
```
GET /api/user/profile
Authorization: Bearer {access_token}
```

#### Update Profile
```
PUT /api/user/profile
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "first_name": "John",
  "last_name": "Doe",
  "phone": "+1234567890"
}
```

## Database Schema

### Users
- User authentication and profile information
- Email verification
- Password reset tokens

### Categories & SubCategories
- Product categorization
- 4 main categories: Men, Women, Kids, Accessories
- Multiple subcategories per category

### Products
- Product details (price, stock, images)
- Sizes and colors (stored as JSON)
- Ratings and reviews count

### Cart Items
- User shopping cart items
- Size and color selections
- Quantity management

### Orders
- Order header information
- Order status tracking
- Payment information
- Delivery address

### Order Items
- Individual items in orders
- Product details at time of purchase
- Price snapshot

### Addresses
- User delivery addresses
- Default address support
- Address type (home, office, etc.)

### Wishlist
- User favorite products

### Reviews
- Product reviews and ratings
- User feedback

### Payments
- Payment transaction records
- Stripe integration

## Testing with Postman/Insomnia

1. Import the API endpoints
2. Set authorization header: `Authorization: Bearer {access_token}`
3. Use test credentials:
   - Email: test@example.com
   - Password: TestPass123!

## Common Issues & Solutions

### Issue: ModuleNotFoundError
**Solution**: Make sure virtual environment is activated and all dependencies are installed
```bash
pip install -r requirements.txt
```

### Issue: Database locked error
**Solution**: Delete famlook.db and restart the app

### Issue: Email not sending
**Solution**: 
- Use Gmail app password (not regular password)
- Enable "Less secure app access" if needed
- Check .env file configuration

### Issue: Stripe payments failing
**Solution**:
- Use Stripe test keys (pk_test_*, sk_test_*)
- Use test card number: 4242 4242 4242 4242
- Any future expiry date and any 3-digit CVC

## Directory Structure

```
famlook-backend/
├── app.py                 # Main Flask application
├── models.py              # Database models
├── config.py              # Configuration
├── utils.py               # Utility functions
├── seed_db.py             # Database seeding
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables
├── famlook.db            # SQLite database (auto-created)
└── README.md             # This file
```

## Security Notes

1. **Never commit .env file** to version control
2. **Change SECRET_KEY and JWT_SECRET_KEY** in production
3. **Use environment variables** for sensitive data
4. **Enable HTTPS** in production
5. **Use strong passwords** for admin accounts
6. **Validate all inputs** on server side
7. **Use CORS carefully** - whitelist specific domains in production

## Deployment

### For Production:

1. Set FLASK_ENV=production
2. Use PostgreSQL instead of SQLite
3. Enable HTTPS
4. Use Gunicorn or similar WSGI server
5. Set up proper logging
6. Configure proper CORS settings
7. Use environment variables for all secrets

Example production run:
```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## Frontend Integration

Connect your React/Vue/Angular frontend:

```javascript
const API_BASE_URL = 'http://localhost:5000/api';

// Example: Login
async function login(email, password) {
  const response = await fetch(`${API_BASE_URL}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password })
  });
  const data = await response.json();
  localStorage.setItem('access_token', data.data.tokens.access_token);
  return data;
}

// Example: Get products
async function getProducts() {
  const response = await fetch(`${API_BASE_URL}/products`);
  return await response.json();
}

// Example: Protected route
async function getCart() {
  const token = localStorage.getItem('access_token');
  const response = await fetch(`${API_BASE_URL}/cart`, {
    headers: { 'Authorization': `Bearer ${token}` }
  });
  return await response.json();
}
```

## Support & Documentation

- Flask Documentation: https://flask.palletsprojects.com/
- SQLAlchemy: https://www.sqlalchemy.org/
- Stripe API: https://stripe.com/docs/api
- JWT: https://flask-jwt-extended.readthedocs.io/

## License

MIT License - Feel free to use for learning and commercial projects

## Author

Created as a complete e-commerce backend template

---

**Happy Coding! 🚀**
