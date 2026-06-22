from flask_mail import Mail, Message
from flask_jwt_extended import create_access_token, create_refresh_token
from functools import wraps
from flask import jsonify, request
from datetime import datetime, timedelta
import secrets
import string

mail = Mail()

# ==================== Authentication Utilities ====================

def generate_tokens(user_id):
    """Generate access and refresh tokens"""
    access_token = create_access_token(identity=user_id)
    refresh_token = create_refresh_token(identity=user_id)
    return {
        'access_token': access_token,
        'refresh_token': refresh_token
    }

def generate_verification_token():
    """Generate a secure random token"""
    return secrets.token_urlsafe(32)

def generate_random_password(length=12):
    """Generate a secure random password"""
    characters = string.ascii_letters + string.digits + string.punctuation
    return ''.join(secrets.choice(characters) for _ in range(length))

# ==================== Email Utilities ====================

def send_verification_email(user_email, verification_token, frontend_url):
    """Send email verification link"""
    try:
        verification_link = f"{frontend_url}/verify-email?token={verification_token}"
        
        msg = Message(
            subject='Verify Your FamLook Account',
            recipients=[user_email],
            html=f"""
            <html>
                <body style="font-family: Arial, sans-serif;">
                    <div style="max-width: 600px; margin: 0 auto;">
                        <h2 style="color: #333;">Welcome to FamLook! 👔👗</h2>
                        <p>Thank you for signing up. Please verify your email address to activate your account.</p>
                        
                        <p style="margin: 30px 0;">
                            <a href="{verification_link}" 
                               style="background-color: #007bff; color: white; padding: 12px 30px; 
                                      text-decoration: none; border-radius: 4px; display: inline-block;">
                                Verify Email Address
                            </a>
                        </p>
                        
                        <p style="color: #666; font-size: 12px;">
                            If you didn't create this account, please ignore this email.
                        </p>
                        
                        <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">
                        <p style="color: #999; font-size: 12px; text-align: center;">
                            © 2024 FamLook. All rights reserved.
                        </p>
                    </div>
                </body>
            </html>
            """
        )
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Error sending verification email: {str(e)}")
        return False

def send_password_reset_email(user_email, reset_token, frontend_url):
    """Send password reset email"""
    try:
        reset_link = f"{frontend_url}/reset-password?token={reset_token}"
        
        msg = Message(
            subject='Reset Your FamLook Password',
            recipients=[user_email],
            html=f"""
            <html>
                <body style="font-family: Arial, sans-serif;">
                    <div style="max-width: 600px; margin: 0 auto;">
                        <h2 style="color: #333;">Password Reset Request</h2>
                        <p>We received a request to reset your password. Click the button below to set a new password.</p>
                        
                        <p style="margin: 30px 0;">
                            <a href="{reset_link}" 
                               style="background-color: #dc3545; color: white; padding: 12px 30px; 
                                      text-decoration: none; border-radius: 4px; display: inline-block;">
                                Reset Password
                            </a>
                        </p>
                        
                        <p style="color: #666; font-size: 12px;">
                            This link will expire in 24 hours. If you didn't request this, please ignore this email.
                        </p>
                        
                        <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">
                        <p style="color: #999; font-size: 12px; text-align: center;">
                            © 2024 FamLook. All rights reserved.
                        </p>
                    </div>
                </body>
            </html>
            """
        )
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Error sending password reset email: {str(e)}")
        return False

def send_order_confirmation_email(user_email, order_number, order_total):
    """Send order confirmation email"""
    try:
        msg = Message(
            subject=f'Order Confirmation - FamLook Order #{order_number}',
            recipients=[user_email],
            html=f"""
            <html>
                <body style="font-family: Arial, sans-serif;">
                    <div style="max-width: 600px; margin: 0 auto;">
                        <h2 style="color: #333;">Order Confirmed! 🎉</h2>
                        <p>Thank you for your purchase at FamLook.</p>
                        
                        <div style="background-color: #f5f5f5; padding: 20px; border-radius: 4px; margin: 20px 0;">
                            <p><strong>Order Number:</strong> {order_number}</p>
                            <p><strong>Order Total:</strong> ${order_total:.2f}</p>
                        </div>
                        
                        <p>We're preparing your order for shipment. You'll receive a tracking number via email once it ships.</p>
                        
                        <p style="color: #666; font-size: 12px;">
                            Thank you for shopping with FamLook!
                        </p>
                        
                        <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">
                        <p style="color: #999; font-size: 12px; text-align: center;">
                            © 2024 FamLook. All rights reserved.
                        </p>
                    </div>
                </body>
            </html>
            """
        )
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Error sending order confirmation email: {str(e)}")
        return False

# ==================== Response Utilities ====================

def success_response(data=None, message="Success", status_code=200):
    """Return a standardized success response"""
    response = {
        'success': True,
        'message': message,
        'data': data
    }
    return jsonify(response), status_code

def error_response(message="Error", status_code=400, errors=None):
    """Return a standardized error response"""
    response = {
        'success': False,
        'message': message,
    }
    if errors:
        response['errors'] = errors
    return jsonify(response), status_code

# ==================== Validation Utilities ====================

def validate_email(email):
    """Validate email format"""
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_password(password):
    """Validate password strength"""
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    if not any(char.isupper() for char in password):
        return False, "Password must contain at least one uppercase letter"
    if not any(char.isdigit() for char in password):
        return False, "Password must contain at least one digit"
    return True, "Password is strong"

def validate_phone(phone):
    """Validate phone number"""
    import re
    pattern = r'^\+?1?\d{9,15}$'
    return re.match(pattern, phone.replace(' ', '').replace('-', '')) is not None

# ==================== Pagination Utilities ====================

def paginate_query(query, page=1, per_page=12):
    """Paginate a SQLAlchemy query"""
    paginated = query.paginate(page=page, per_page=per_page, error_out=False)
    return {
        'items': [item.to_dict() if hasattr(item, 'to_dict') else item for item in paginated.items],
        'total': paginated.total,
        'pages': paginated.pages,
        'current_page': page,
        'per_page': per_page
    }
