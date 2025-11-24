import random
from django.contrib.sessions.models import Session
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.contrib.auth.hashers import make_password, check_password
from .models import AppUser, UserSession
import json

def parse_json(request):
    return json.loads(request.body.decode())

def request_otp():
    return ''.join([str(random.randint(0, 9)) for _ in range(6)])

@csrf_exempt
def registeration(request):
    try:
        if request.method != "POST":
            return JsonResponse({"description": "Method not allowed"}, status=405)

        data = parse_json(request)
        email = (data.get("email") or "").strip().lower()
        password = data.get("password")

        if not email or not password:
            return JsonResponse({"description": "Missing Fields"}, status=400)

        if AppUser.objects.filter(email=email).exists():
            return JsonResponse({"description": "Already exists"}, status=400)

        otp = request_otp()
        hashed_password = make_password(password)
        AppUser.objects.create(email=email, password=hashed_password, otp=otp)
        
        return JsonResponse({"description": "User created and OTP sent for verification", "otp": otp}, status=201)
    except Exception as e:
        return JsonResponse({"description": "Internal server error", "error": str(e)}, status=500)

@csrf_exempt
def verify_otp(request):
    try:
        if request.method != "POST":
            return JsonResponse({"description": "Method not allowed"}, status=405)

        data = parse_json(request)
        email = (data.get("email") or "").strip().lower()
        otp = data.get("otp")

        if not email or not otp:
            return JsonResponse({"description": "Missing Fields"}, status=400)

        user = AppUser.objects.get(email=email, otp=otp)
        user.is_verified = True
        user.save()
        return JsonResponse({"description": "User verified and registered successfully"}, status=200)
    
    except AppUser.DoesNotExist:
        return JsonResponse({"description": "Invalid OTP"}, status=400)
    except Exception as e:
        return JsonResponse({"description": "Internal server error", "error": str(e)}, status=500)

@csrf_exempt
def signin(request):
    if request.method != "POST":
        return JsonResponse({"description": "Method not allowed"}, status=405)

    data = parse_json(request)
    email = (data.get("email") or "").strip().lower()
    password = data.get("password")

    if not email or not password:
        return JsonResponse({"description": "Missing Fields"}, status=400)

    try:
        user = AppUser.objects.get(email=email)
    except AppUser.DoesNotExist:
        return JsonResponse({"description": "Invalid credentials"}, status=400)

    if not user.is_verified:
        return JsonResponse({"description": "User not verified"}, status=400)

    if not check_password(password, user.password):
        return JsonResponse({"description": "Invalid credentials"}, status=400)

    active_sessions = UserSession.objects.filter(user=user)
    
    # If 3rd login, delete previous 2 sessions
    if active_sessions.count() >= 2:
        for user_session in active_sessions:
            try:
                Session.objects.get(session_key=user_session.session_key).delete()
            except Session.DoesNotExist:
                pass
            user_session.delete()
    
    # Create new session
    request.session['user_id'] = user.id
    request.session['email'] = user.email
    request.session.save()
    
    # Store in database
    UserSession.objects.create(user=user, session_key=request.session.session_key)
    
    return JsonResponse({
        "description": "Login successful",
        "session_id": request.session.session_key
    }, status=200)

@csrf_exempt
def logout(request):
    try:
        if request.method != "POST":
            return JsonResponse({"description": "Method not allowed"}, status=405)

        user_id = request.session.get('user_id')
        if not user_id:
            return JsonResponse({"description": "Not logged in"}, status=400)
        
        session_key = request.session.session_key
        UserSession.objects.filter(user_id=user_id, session_key=session_key).delete()
        request.session.flush()
        
        return JsonResponse({"description": "Logout successful"}, status=200)
    except Exception as e:
        return JsonResponse({"description": "Internal server error", "error": str(e)}, status=500)