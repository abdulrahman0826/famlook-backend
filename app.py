from flask import Flask, request, jsonify, current_app
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from flask_mail import Mail
from config import config
from models import db, User, Category, SubCategory, Product, CartItem, Address, Order, OrderItem, Wishlist, Review, Payment
from utils import success_response, error_response, send_verification_email, send_password_reset_email, send_order_confirmation_email, generate_tokens, generate_verification_token, validate_email, validate_password, validate_phone, paginate_query
from seed_db import seed_database
import os
from datetime import datetime, timedelta
import stripe
import json

app = Flask(__name__)
app.config.from_object(config[os.getenv('FLASK_ENV', 'development')])

# Initialize extensions
db.init_app(app)
CORS(app, resources={r"/api/*": {"origins": "*"}})
jwt = JWTManager(app)
mail = Mail(app)

# Configure Stripe
stripe.api_key = app.config['STRIPE_SECRET_KEY']

# Create tables and seed database
with app.app_context():
    db.create_all()
    seed_database()

# ==================== AUTHENTICATION ROUTES ====================

@app.route('/api/auth/signup', methods=['POST'])
def signup():
    """User registration endpoint"""
    try:
        data = request.get_json()
        
        # Validation
        if not data.get('email') or not data.get('password') or not data.get('username'):
            return error_response('Email, username, and password are required', 400)
        
        if not validate_email(data['email']):
            return error_response('Invalid email format', 400)
        
        is_valid, message = validate_password(data['password'])
        if not is_valid:
            return error_response(message, 400)
        
        # Check if user exists
        if User.query.filter_by(email=data['email']).first():
            return error_response('Email already registered', 400)
        
        if User.query.filter_by(username=data['username']).first():
            return error_response('Username already taken', 400)
        
        # Create new user
        user = User(
            username=data['username'],
            email=data['email'],
            first_name=data.get('first_name', ''),
            last_name=data.get('last_name', ''),
            phone=data.get('phone', ''),
            email_verification_token=generate_verification_token()
        )
        user.set_password(data['password'])
        
        db.session.add(user)
        db.session.commit()
        
        # Send verification email
        send_verification_email(user.email, user.email_verification_token, app.config['FRONTEND_URL'])
        
        tokens = generate_tokens(user.id)
        return success_response({
            'user': user.to_dict(),
            'tokens': tokens,
            'message': 'Registration successful. Please verify your email.'
        }, 'User registered successfully', 201)
        
    except Exception as e:
        db.session.rollback()
        return error_response(f'Registration failed: {str(e)}', 500)

@app.route('/api/auth/login', methods=['POST'])
def login():
    """User login endpoint"""
    try:
        data = request.get_json()
        
        if not data.get('email') or not data.get('password'):
            return error_response('Email and password are required', 400)
        
        user = User.query.filter_by(email=data['email']).first()
        if not user or not user.check_password(data['password']):
            return error_response('Invalid email or password', 401)
        
        tokens = generate_tokens(user.id)
        return success_response({
            'user': user.to_dict(),
            'tokens': tokens
        }, 'Login successful')
        
    except Exception as e:
        return error_response(f'Login failed: {str(e)}', 500)

@app.route('/api/auth/verify-email', methods=['POST'])
def verify_email():
    """Verify user email"""
    try:
        data = request.get_json()
        token = data.get('token')
        
        if not token:
            return error_response('Verification token is required', 400)
        
        user = User.query.filter_by(email_verification_token=token).first()
        if not user:
            return error_response('Invalid verification token', 400)
        
        user.is_email_verified = True
        user.email_verification_token = None
        db.session.commit()
        
        return success_response(None, 'Email verified successfully')
        
    except Exception as e:
        db.session.rollback()
        return error_response(f'Verification failed: {str(e)}', 500)

@app.route('/api/auth/forgot-password', methods=['POST'])
def forgot_password():
    """Request password reset"""
    try:
        data = request.get_json()
        email = data.get('email')
        
        if not email:
            return error_response('Email is required', 400)
        
        user = User.query.filter_by(email=email).first()
        if not user:
            return success_response(None, 'If email exists, reset link has been sent')
            
        user.reset_token = generate_verification_token()
        db.session.commit()
        
        send_password_reset_email(user.email, user.reset_token, app.config['FRONTEND_URL'])
        
        return success_response(None, 'Password reset link sent to email')
        
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed: {str(e)}', 500)

@app.route('/api/auth/reset-password', methods=['POST'])
def reset_password():
    """Reset password with token"""
    try:
        data = request.get_json()
        token = data.get('token')
        new_password = data.get('password')
        
        if not token or not new_password:
            return error_response('Token and password are required', 400)
        
        is_valid, message = validate_password(new_password)
        if not is_valid:
            return error_response(message, 400)
        
        user = User.query.filter_by(reset_token=token).first()
        if not user:
            return error_response('Invalid reset token', 400)
        
        user.set_password(new_password)
        user.reset_token = None
        db.session.commit()
        
        return success_response(None, 'Password reset successfully')
        
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed: {str(e)}', 500)

# ==================== CATEGORY ROUTES ====================

@app.route('/api/categories', methods=['GET'])
def get_categories():
    """Get all categories"""
    try:
        categories = Category.query.all()
        return success_response([cat.to_dict() for cat in categories], 'Categories retrieved')
    except Exception as e:
        return error_response(f'Failed: {str(e)}', 500)

@app.route('/api/categories/<category_id>', methods=['GET'])
def get_category(category_id):
    """Get category with subcategories"""
    try:
        category = Category.query.get(category_id)
        if not category:
            return error_response('Category not found', 404)
        
        data = category.to_dict()
        data['subcategories'] = [sc.to_dict() for sc in category.subcategories]
        return success_response(data, 'Category retrieved')
    except Exception as e:
        return error_response(f'Failed: {str(e)}', 500)

# ==================== PRODUCT ROUTES ====================

@app.route('/api/products', methods=['GET'])
def get_products():
    """Get all products with filtering and pagination"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 12, type=int)
        category_id = request.args.get('category_id')
        subcategory_id = request.args.get('subcategory_id')
        search = request.args.get('search', '').lower()
        sort = request.args.get('sort', 'newest')
        
        query = Product.query.filter_by(is_active=True)
        
        if category_id:
            query = query.filter_by(category_id=category_id)
        if subcategory_id:
            query = query.filter_by(subcategory_id=subcategory_id)
        if search:
            query = query.filter(Product.name.ilike(f'%{search}%'))
        
        # Sorting
        if sort == 'price_low':
            query = query.order_by(Product.price.asc())
        elif sort == 'price_high':
            query = query.order_by(Product.price.desc())
        elif sort == 'rating':
            query = query.order_by(Product.rating.desc())
        else:
            query = query.order_by(Product.created_at.desc())
        
        result = paginate_query(query, page, per_page)
        return success_response(result, 'Products retrieved')
    except Exception as e:
        return error_response(f'Failed: {str(e)}', 500)

@app.route('/api/products/<product_id>', methods=['GET'])
def get_product(product_id):
    """Get single product with reviews"""
    try:
        product = Product.query.get(product_id)
        if not product:
            return error_response('Product not found', 404)
        
        data = product.to_dict(include_reviews=True)
        return success_response(data, 'Product retrieved')
    except Exception as e:
        return error_response(f'Failed: {str(e)}', 500)

# ==================== CART ROUTES ====================

@app.route('/api/cart', methods=['GET'])
@jwt_required()
def get_cart():
    """Get user's cart"""
    try:
        user_id = get_jwt_identity()
        cart_items = CartItem.query.filter_by(user_id=user_id).all()
        
        total_price = sum(item.product.price * item.quantity for item in cart_items)
        
        return success_response({
            'items': [item.to_dict() for item in cart_items],
            'total': total_price,
            'count': len(cart_items)
        }, 'Cart retrieved')
    except Exception as e:
        return error_response(f'Failed: {str(e)}', 500)

@app.route('/api/cart/add', methods=['POST'])
@jwt_required()
def add_to_cart():
    """Add item to cart"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        product_id = data.get('product_id')
        quantity = data.get('quantity', 1)
        size = data.get('size')
        color = data.get('color')
        
        product = Product.query.get(product_id)
        if not product:
            return error_response('Product not found', 404)
        
        if product.stock < quantity:
            return error_response('Insufficient stock', 400)
        
        # Check if item already in cart
        cart_item = CartItem.query.filter_by(
            user_id=user_id,
            product_id=product_id,
            size=size,
            color=color
        ).first()
        
        if cart_item:
            cart_item.quantity += quantity
        else:
            cart_item = CartItem(
                user_id=user_id,
                product_id=product_id,
                quantity=quantity,
                size=size,
                color=color
            )
            db.session.add(cart_item)
        
        db.session.commit()
        return success_response(cart_item.to_dict(), 'Item added to cart', 201)
        
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed: {str(e)}', 500)

@app.route('/api/cart/update/<cart_item_id>', methods=['PUT'])
@jwt_required()
def update_cart_item(cart_item_id):
    """Update cart item quantity"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        quantity = data.get('quantity')
        
        cart_item = CartItem.query.get(cart_item_id)
        if not cart_item or cart_item.user_id != user_id:
            return error_response('Cart item not found', 404)
        
        if quantity <= 0:
            db.session.delete(cart_item)
        else:
            if cart_item.product.stock < quantity:
                return error_response('Insufficient stock', 400)
            cart_item.quantity = quantity
        
        db.session.commit()
        return success_response(None, 'Cart updated')
        
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed: {str(e)}', 500)

@app.route('/api/cart/remove/<cart_item_id>', methods=['DELETE'])
@jwt_required()
def remove_from_cart(cart_item_id):
    """Remove item from cart"""
    try:
        user_id = get_jwt_identity()
        cart_item = CartItem.query.get(cart_item_id)
        
        if not cart_item or cart_item.user_id != user_id:
            return error_response('Cart item not found', 404)
        
        db.session.delete(cart_item)
        db.session.commit()
        
        return success_response(None, 'Item removed from cart')
        
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed: {str(e)}', 500)

@app.route('/api/cart/clear', methods=['DELETE'])
@jwt_required()
def clear_cart():
    """Clear entire cart"""
    try:
        user_id = get_jwt_identity()
        CartItem.query.filter_by(user_id=user_id).delete()
        db.session.commit()
        
        return success_response(None, 'Cart cleared')
        
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed: {str(e)}', 500)

# ==================== ADDRESS ROUTES ====================

@app.route('/api/addresses', methods=['GET'])
@jwt_required()
def get_addresses():
    """Get user's addresses"""
    try:
        user_id = get_jwt_identity()
        addresses = Address.query.filter_by(user_id=user_id).all()
        
        return success_response([addr.to_dict() for addr in addresses], 'Addresses retrieved')
    except Exception as e:
        return error_response(f'Failed: {str(e)}', 500)

@app.route('/api/addresses/add', methods=['POST'])
@jwt_required()
def add_address():
    """Add new address"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        required_fields = ['address_line1', 'city', 'state', 'postal_code', 'country', 'phone']
        if not all(data.get(field) for field in required_fields):
            return error_response('All address fields are required', 400)
        
        if not validate_phone(data['phone']):
            return error_response('Invalid phone number', 400)
        
        address = Address(
            user_id=user_id,
            address_line1=data['address_line1'],
            address_line2=data.get('address_line2'),
            city=data['city'],
            state=data['state'],
            postal_code=data['postal_code'],
            country=data['country'],
            phone=data['phone'],
            address_type=data.get('address_type', 'home'),
            is_default=data.get('is_default', False)
        )
        
        db.session.add(address)
        db.session.commit()
        
        return success_response(address.to_dict(), 'Address added', 201)
        
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed: {str(e)}', 500)

@app.route('/api/addresses/<address_id>', methods=['PUT'])
@jwt_required()
def update_address(address_id):
    """Update address"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        address = Address.query.get(address_id)
        if not address or address.user_id != user_id:
            return error_response('Address not found', 404)
        
        for field in ['address_line1', 'address_line2', 'city', 'state', 'postal_code', 'country', 'phone', 'address_type']:
            if field in data:
                setattr(address, field, data[field])
        
        db.session.commit()
        return success_response(address.to_dict(), 'Address updated')
        
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed: {str(e)}', 500)

@app.route('/api/addresses/<address_id>', methods=['DELETE'])
@jwt_required()
def delete_address(address_id):
    """Delete address"""
    try:
        user_id = get_jwt_identity()
        address = Address.query.get(address_id)
        
        if not address or address.user_id != user_id:
            return error_response('Address not found', 404)
        
        db.session.delete(address)
        db.session.commit()
        
        return success_response(None, 'Address deleted')
        
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed: {str(e)}', 500)

# ==================== ORDER ROUTES ====================

@app.route('/api/orders/create', methods=['POST'])
@jwt_required()
def create_order():
    """Create new order"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        cart_items = CartItem.query.filter_by(user_id=user_id).all()
        if not cart_items:
            return error_response('Cart is empty', 400)
        
        # Create order
        order_number = f"FML-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
        
        subtotal = sum(item.product.price * item.quantity for item in cart_items)
        tax = subtotal * 0.1  # 10% tax
        shipping_cost = 10.0 if subtotal > 100 else 15.0
        discount = data.get('discount', 0)
        total = subtotal + tax + shipping_cost - discount
        
        order = Order(
            user_id=user_id,
            order_number=order_number,
            subtotal=subtotal,
            tax=tax,
            shipping_cost=shipping_cost,
            discount=discount,
            total=total,
            delivery_address=data.get('delivery_address'),
            notes=data.get('notes', ''),
            estimated_delivery=datetime.utcnow() + timedelta(days=5),
            status='pending',
            payment_status='pending'
        )
        
        # Add order items
        for cart_item in cart_items:
            order_item = OrderItem(
                product_id=cart_item.product_id,
                quantity=cart_item.quantity,
                price=cart_item.product.price,
                size=cart_item.size,
                color=cart_item.color
            )
            order.items.append(order_item)
            
            # Update stock
            cart_item.product.stock -= cart_item.quantity
        
        db.session.add(order)
        db.session.commit()
        
        # Clear cart
        CartItem.query.filter_by(user_id=user_id).delete()
        db.session.commit()
        
        # Send confirmation email
        user = User.query.get(user_id)
        send_order_confirmation_email(user.email, order.order_number, order.total)
        
        return success_response(order.to_dict(), 'Order created successfully', 201)
        
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed: {str(e)}', 500)

@app.route('/api/orders', methods=['GET'])
@jwt_required()
def get_orders():
    """Get user's orders"""
    try:
        user_id = get_jwt_identity()
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        query = Order.query.filter_by(user_id=user_id).order_by(Order.created_at.desc())
        result = paginate_query(query, page, per_page)
        
        return success_response(result, 'Orders retrieved')
    except Exception as e:
        return error_response(f'Failed: {str(e)}', 500)

@app.route('/api/orders/<order_id>', methods=['GET'])
@jwt_required()
def get_order(order_id):
    """Get order details"""
    try:
        user_id = get_jwt_identity()
        order = Order.query.get(order_id)
        
        if not order or order.user_id != user_id:
            return error_response('Order not found', 404)
        
        return success_response(order.to_dict(), 'Order retrieved')
    except Exception as e:
        return error_response(f'Failed: {str(e)}', 500)

# ==================== PAYMENT ROUTES ====================

@app.route('/api/payments/create-intent', methods=['POST'])
@jwt_required()
def create_payment_intent():
    """Create Stripe payment intent"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        order_id = data.get('order_id')
        
        order = Order.query.get(order_id)
        if not order or order.user_id != user_id:
            return error_response('Order not found', 404)
        
        # Create Stripe payment intent
        intent = stripe.PaymentIntent.create(
            amount=int(order.total * 100),  # Convert to cents
            currency='usd',
            payment_metadata={
                'order_id': order_id,
                'user_id': user_id
            }
        )
        
        return success_response({
            'client_secret': intent.client_secret,
            'intent_id': intent.id
        }, 'Payment intent created')
        
    except stripe.error.StripeError as e:
        return error_response(f'Payment failed: {str(e)}', 500)
    except Exception as e:
        return error_response(f'Failed: {str(e)}', 500)

@app.route('/api/payments/confirm', methods=['POST'])
@jwt_required()
def confirm_payment():
    """Confirm payment"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        order_id = data.get('order_id')
        payment_intent_id = data.get('payment_intent_id')
        
        order = Order.query.get(order_id)
        if not order or order.user_id != user_id:
            return error_response('Order not found', 404)
        
        # Verify payment intent with Stripe
        intent = stripe.PaymentIntent.retrieve(payment_intent_id)
        
        if intent.status == 'succeeded':
            # Update order payment status
            order.payment_status = 'completed'
            order.status = 'confirmed'
            order.transaction_id = payment_intent_id
            
            # Create payment record
            payment = Payment(
                order_id=order_id,
                user_id=user_id,
                amount=order.total,
                payment_method='stripe',
                transaction_id=payment_intent_id,
                status='completed',
                payment_metadata={'intent_id': payment_intent_id}
            )
            
            db.session.add(payment)
            db.session.commit()
            
            return success_response(order.to_dict(), 'Payment confirmed successfully')
        else:
            order.payment_status = 'failed'
            db.session.commit()
            return error_response('Payment failed', 400)
        
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed: {str(e)}', 500)

# ==================== USER PROFILE ROUTES ====================

@app.route('/api/user/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """Get user profile"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return error_response('User not found', 404)
        
        return success_response(user.to_dict(), 'Profile retrieved')
    except Exception as e:
        return error_response(f'Failed: {str(e)}', 500)

@app.route('/api/user/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """Update user profile"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return error_response('User not found', 404)
        
        data = request.get_json()
        
        for field in ['first_name', 'last_name', 'phone']:
            if field in data:
                setattr(user, field, data[field])
        
        if 'phone' in data and data['phone'] and not validate_phone(data['phone']):
            return error_response('Invalid phone number', 400)
        
        db.session.commit()
        return success_response(user.to_dict(), 'Profile updated')
        
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed: {str(e)}', 500)

# ==================== REVIEW ROUTES ====================

@app.route('/api/reviews/product/<product_id>', methods=['GET'])
def get_product_reviews(product_id):
    """Get product reviews"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        query = Review.query.filter_by(product_id=product_id).order_by(Review.created_at.desc())
        result = paginate_query(query, page, per_page)
        
        return success_response(result, 'Reviews retrieved')
    except Exception as e:
        return error_response(f'Failed: {str(e)}', 500)

@app.route('/api/reviews/add', methods=['POST'])
@jwt_required()
def add_review():
    """Add product review"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        product_id = data.get('product_id')
        rating = data.get('rating')
        title = data.get('title')
        comment = data.get('comment')
        
        if not all([product_id, rating]):
            return error_response('Product ID and rating are required', 400)
        
        if not 1 <= rating <= 5:
            return error_response('Rating must be between 1 and 5', 400)
        
        product = Product.query.get(product_id)
        if not product:
            return error_response('Product not found', 404)
        
        review = Review(
            product_id=product_id,
            user_id=user_id,
            rating=rating,
            title=title,
            comment=comment
        )
        
        # Update product rating
        all_reviews = Review.query.filter_by(product_id=product_id).all()
        total_rating = sum(r.rating for r in all_reviews) + rating
        product.rating = total_rating / (len(all_reviews) + 1)
        product.reviews_count = len(all_reviews) + 1
        
        db.session.add(review)
        db.session.commit()
        
        return success_response(review.to_dict(), 'Review added successfully', 201)
        
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed: {str(e)}', 500)

# ==================== WISHLIST ROUTES ====================

@app.route('/api/wishlist', methods=['GET'])
@jwt_required()
def get_wishlist():
    """Get user's wishlist"""
    try:
        user_id = get_jwt_identity()
        wishlist_items = Wishlist.query.filter_by(user_id=user_id).all()
        
        return success_response([item.to_dict() for item in wishlist_items], 'Wishlist retrieved')
    except Exception as e:
        return error_response(f'Failed: {str(e)}', 500)

@app.route('/api/wishlist/add', methods=['POST'])
@jwt_required()
def add_to_wishlist():
    """Add product to wishlist"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        product_id = data.get('product_id')
        
        product = Product.query.get(product_id)
        if not product:
            return error_response('Product not found', 404)
        
        # Check if already in wishlist
        existing = Wishlist.query.filter_by(user_id=user_id, product_id=product_id).first()
        if existing:
            return error_response('Product already in wishlist', 400)
        
        wishlist_item = Wishlist(user_id=user_id, product_id=product_id)
        db.session.add(wishlist_item)
        db.session.commit()
        
        return success_response(wishlist_item.to_dict(), 'Added to wishlist', 201)
        
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed: {str(e)}', 500)

@app.route('/api/wishlist/<product_id>', methods=['DELETE'])
@jwt_required()
def remove_from_wishlist(product_id):
    """Remove product from wishlist"""
    try:
        user_id = get_jwt_identity()
        
        wishlist_item = Wishlist.query.filter_by(user_id=user_id, product_id=product_id).first()
        if not wishlist_item:
            return error_response('Item not in wishlist', 404)
        
        db.session.delete(wishlist_item)
        db.session.commit()
        
        return success_response(None, 'Removed from wishlist')
        
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed: {str(e)}', 500)

# ==================== ERROR HANDLERS ====================

@app.errorhandler(404)
def not_found(error):
    return error_response('Endpoint not found', 404)

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return error_response('Internal server error', 500)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
