# users/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
import uuid
import secrets

from .serializers import (
    RegisterSerializer,
    UserSerializer,
    UserProfileUpdateSerializer,
    PasswordResetSerializer,
    PasswordResetConfirmSerializer,
    EmailVerificationSerializer,
    ChangePasswordSerializer,
)
from .models import User


class RegisterView(APIView):
    permission_classes = [AllowAny]  # Registration is public
    
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        # Generate and send email verification token
        try:
            verification_token = user.generate_email_verification_token()
            
            # Send verification email in production
            if settings.EMAIL_BACKEND != 'django.core.mail.backends.console.EmailBackend':
                send_mail(
                    'Verify your e-Market account',
                    f'Click here to verify your email: https://yourdomain.com/api/auth/email-verify/?token={verification_token}',
                    settings.DEFAULT_FROM_EMAIL or settings.DEFAULT_EMAIL,
                    [user.email],
                    fail_silently=False,
                )
        except Exception:
            pass  # Don't fail registration if email fails
        
        return Response({
            "user": UserSerializer(user).data,
            "message": "Registration successful. Please check your email to verify your account."
        }, status=status.HTTP_201_CREATED)


class UserProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)

    def put(self, request):
        serializer = UserProfileUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        """Allow partial updates"""
        return self.put(request)


class PasswordResetRequestView(APIView):
    """Request password reset - sends email with reset link"""
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = PasswordResetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        email = serializer.validated_data['email']
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            # Don't reveal if email exists
            return Response({
                "message": "If the email exists, a reset link has been sent"
            })
        
        # Generate password reset token
        reset_token = user.generate_password_reset_token()
        
        # Send password reset email
        try:
            if settings.EMAIL_BACKEND != 'django.core.mail.backends.console.EmailBackend':
                send_mail(
                    'Password Reset Request - e-Market',
                    f'Click here to reset your password: https://yourdomain.com/api/auth/password-reset/confirm/?token={reset_token}',
                    settings.DEFAULT_FROM_EMAIL or settings.DEFAULT_EMAIL,
                    [email],
                    fail_silently=False,
                )
        except Exception:
            pass  # Don't reveal email errors
        
        return Response({
            "message": "If the email exists, a reset link has been sent"
        })


class PasswordResetConfirmView(APIView):
    """Confirm password reset with new password"""
    permission_classes = [AllowAny]
    
    def post(self, request):
        token = request.data.get("token")
        if not token:
            return Response(
                {"error": "Token is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Look up user by reset token
        try:
            user = User.objects.get(password_reset_token=token)
        except User.DoesNotExist:
            return Response(
                {"error": "Invalid or expired token"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Verify token is valid
        if not user.is_password_reset_token_valid(token):
            return Response(
                {"error": "Token has expired"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Update password
        user.set_password(serializer.validated_data['new_password'])
        user.clear_password_reset_token()
        
        return Response({
            "message": "Password has been reset successfully"
        })


class EmailVerificationView(APIView):
    """Verify user email"""
    permission_classes = [AllowAny]
    
    def get(self, request):
        """Allow GET request for email verification via URL link"""
        token = request.query_params.get('token')
        if not token:
            token = request.GET.get('token')
        
        if not token:
            return Response(
                {"error": "Token is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        return self._verify_token(token)
    
    def post(self, request):
        """Allow POST for API-based verification"""
        token = request.data.get('token')
        if not token:
            return Response(
                {"error": "Token is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        return self._verify_token(token)
    
    def _verify_token(self, token):
        # Look up user by verification token
        try:
            user = User.objects.get(email_verification_token=token)
        except User.DoesNotExist:
            return Response(
                {"error": "Invalid verification token"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Verify token is valid
        if not user.is_email_verification_token_valid(token):
            return Response(
                {"error": "Verification token has expired"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Mark user as verified
        user.is_verified = True
        user.clear_email_verification_token()
        user.save()
        
        return Response({
            "message": "Email verified successfully. You can now login."
        })


class ChangePasswordView(APIView):
    """Change password while logged in"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        
        user = request.user
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        
        return Response({
            "message": "Password changed successfully"
        })


class LogoutView(APIView):
    """Logout - blacklist the token"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            # Get the refresh token from request
            refresh_token = request.data.get("refresh_token")
            if refresh_token:
                token = RefreshToken(refresh_token)
                # Blacklist the token
                token.blacklist()
                return Response({
                    "message": "Logged out successfully"
                })
            else:
                return Response({
                    "message": "Logout successful (token not provided for blacklisting)"
                })
        except Exception as e:
            return Response({
                "message": "Logout successful"
            })
