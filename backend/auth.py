from functools import wraps
from flask import request, jsonify, g, current_app
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadTimeSignature
from models import db, User

TOKEN_EXPIRATION_SECONDS = 86400

def get_serializer():
    return URLSafeTimedSerializer(current_app.config['SECRET_KEY'])

def generate_auth_token(user):
    """Generate a signed cryptographic auth token containing user ID and role."""
    s = get_serializer()
    return s.dumps({
        'user_id': user.id,
        'email': user.email,
        'role': user.role
    })

def decode_auth_token(token):
    """Decode and verify auth token, returns payload dict or None."""
    s = get_serializer()
    try:
        data = s.loads(token, max_age=TOKEN_EXPIRATION_SECONDS)
        return data
    except (SignatureExpired, BadTimeSignature, Exception):
        return None

def get_current_user():
    """Extract and authenticate user from request Authorization header or cookie."""
    auth_header = request.headers.get('Authorization', '')
    token = None
    if auth_header.startswith('Bearer '):
        token = auth_header.split(' ', 1)[1].strip()
    elif 'token' in request.cookies:
        token = request.cookies.get('token')
    elif 'token' in request.args:
        token = request.args.get('token')

    if not token:
        g.current_user = None
        g._current_token = None
        return None

    if getattr(g, '_current_token', None) == token and getattr(g, 'current_user', None) is not None:
        return g.current_user

    payload = decode_auth_token(token)
    if not payload:
        g.current_user = None
        g._current_token = None
        return None

    user = db.session.get(User, payload.get('user_id'))
    if user and user.is_active:
        g.current_user = user
        g._current_token = token
        return user

    g.current_user = None
    g._current_token = None
    return None

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({'error': 'Authentication required. Please log in.'}), 401
        return f(*args, **kwargs)
    return decorated_function

def roles_required(*allowed_roles):
    """Decorator to require one of the specified roles."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            user = get_current_user()
            if not user:
                return jsonify({'error': 'Authentication required. Please log in.'}), 401
            if user.role not in allowed_roles:
                return jsonify({'error': f'Access forbidden. Requires {allowed_roles} role.'}), 403
            return f(*args, **kwargs)
        return decorated_function
    return decorator
