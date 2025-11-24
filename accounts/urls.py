from django.urls import path
from .views import registeration, verify_otp, signin, logout

urlpatterns = [
    path("auth/register", registeration),
    path("auth/verify-otp", verify_otp),
    path("auth/signin", signin),
    path("auth/logout", logout),

]
