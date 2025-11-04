import hmac
import hashlib
import json
import qrcode
from io import BytesIO
import base64
from django.utils import timezone
from django.conf import settings
from datetime import timedelta
import razorpay

def generate_qr_token(store_secret, order_id, expiry):
    """Generate HMAC token for QR code"""
    message = f"{order_id}||{expiry.isoformat()}"
    token = hmac.new(
        store_secret.encode(),
        message.encode(),
        hashlib.sha256
    ).hexdigest()
    return token

def verify_qr_token(store_secret, order_id, expiry, token):
    """Verify HMAC token"""
    expected_token = generate_qr_token(store_secret, order_id, expiry)
    return hmac.compare_digest(expected_token, token)

def generate_order_qr(order):
    """Generate QR code for order"""
    expiry = timezone.now() + timedelta(minutes=10)
    token = generate_qr_token(order.store.secret_key, order.id, expiry)
    
    # Update order
    order.qr_token = token
    order.qr_expiry = expiry
    order.save()
    
    # Create QR payload
    qr_data = {
        'order_id': order.id,
        'expiry': expiry.isoformat(),
        'token': token,
        'store_id': order.store.id
    }
    
    # Generate QR code
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(json.dumps(qr_data))
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format='PNG')
    img_str = base64.b64encode(buffer.getvalue()).decode()
    
    return f"data:image/png;base64,{img_str}"

def calculate_optimal_pickup_time(store):
    """Calculate optimal pickup time (15-30 minutes from now)"""
    return timezone.now() + timedelta(minutes=20)

def verify_razorpay_signature(order_id, payment_id, signature):
    """Verify Razorpay payment signature"""
    client = razorpay.Client(auth=(
        settings.RAZORPAY_KEY_ID,
        settings.RAZORPAY_KEY_SECRET
    ))
    
    try:
        params_dict = {
            'razorpay_order_id': order_id,
            'razorpay_payment_id': payment_id,
            'razorpay_signature': signature
        }
        client.utility.verify_payment_signature(params_dict)
        return True
    except:
        return False

def create_razorpay_order(amount, currency='INR'):
    """Create Razorpay order"""
    client = razorpay.Client(auth=(
        settings.RAZORPAY_KEY_ID,
        settings.RAZORPAY_KEY_SECRET
    ))
    
    data = {
        'amount': int(amount * 100),  # Convert to paise
        'currency': currency,
        'payment_capture': 1
    }
    
    return client.order.create(data=data)