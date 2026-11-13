"""Forms for Module 1: authentication, registration and profiles.

All validation is performed on the server via Django Forms.
"""
import re

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model

User = get_user_model()

# Ugandan phone numbers: +256771234567 or 0771234567
UGANDA_PHONE_RE = re.compile(r"^(\+256|0)[0-9]{9}$")

# Bootstrap classes applied to every widget by default.
_BOOTSTRAP = {
    forms.CheckboxInput: "form-check-input",
    forms.Select: "form-select",
}


def _bootstrapize(form):
    """Give every widget a sensible Bootstrap 5 class unless it has one."""
    for field in form.fields.values():
        widget = field.widget
        if "class" in widget.attrs:
            continue
        for widget_type, css in _BOOTSTRAP.items():
            if isinstance(widget, widget_type):
                widget.attrs["class"] = css
                break
        else:
            widget.attrs["class"] = "form-control"


class LoginForm(forms.Form):
    """Username + password with a verification check.

    Subclassing AuthenticationForm directly would work, but a plain Form
    keeps the verification rule explicit and easy to explain.
    """

    username = forms.CharField(
        label="Username or email",
        widget=forms.TextInput(
            attrs={"class": "form-control", "autofocus": True, "autocomplete": "username"}
        ),
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "autocomplete": "current-password"}
        ),
    )

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        super().__init__(*args, **kwargs)
        self.user = None

    def clean(self):
        cleaned_data = super().clean()
        username = cleaned_data.get("username")
        password = cleaned_data.get("password")
        if username and password:
            from django.contrib.auth import authenticate

            # Allow login with username OR email address.
            auth_username = username
            if "@" in username:
                match = User.objects.filter(email__iexact=username).first()
                auth_username = match.username if match else None
            self.user = (
                authenticate(self.request, username=auth_username, password=password)
                if auth_username
                else None
            )
            if self.user is None:
                raise forms.ValidationError(
                    "Invalid username or password. Please try again."
                )
            if not self.user.is_verified and not self.user.is_superuser:
                raise forms.ValidationError(
                    "Your account is not verified yet. Open the verification "
                    "link we sent you, or request a new one."
                )
        return cleaned_data


class RegisterForm(UserCreationForm):
    """Registration for farmers, buyers and cooperative officers.

    The ADMIN role is deliberately absent from the choices: administrators
    are created by existing administrators only.
    """

    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True, help_text="Used for account verification.")
    phone_number = forms.CharField(
        max_length=20,
        required=False,
        help_text="Ugandan format: +256771234567 or 0771234567.",
    )
    role = forms.ChoiceField(
        choices=[
            (User.Role.FARMER, "Farmer — I sell produce"),
            (User.Role.BUYER, "Buyer — I purchase produce"),
            (User.Role.OFFICER, "Cooperative Officer — I manage a cooperative"),
        ],
        widget=forms.Select(attrs={"class": "form-select"}),
        help_text="Choose how you will use the platform.",
    )
    terms = forms.BooleanField(
        required=True,
        label="I accept the terms of use and fair-trade principles",
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "phone_number",
            "role",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _bootstrapize(self)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "An account with this email address already exists."
            )
        return email

    def clean_phone_number(self):
        phone = self.cleaned_data.get("phone_number", "").strip()
        if phone and not UGANDA_PHONE_RE.match(phone):
            raise forms.ValidationError(
                "Enter a valid Ugandan number, e.g. +256771234567 or 0771234567."
            )
        return phone

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = self.cleaned_data["role"]
        # New accounts must verify before they can log in.
        user.is_verified = False
        if commit:
            user.save()
        return user


class ProfileForm(forms.ModelForm):
    """Edit basic profile details. Username and role are read-only."""

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "phone_number")
        widgets = {
            "first_name": forms.TextInput(attrs={"placeholder": "Given name"}),
            "last_name": forms.TextInput(attrs={"placeholder": "Family name"}),
            "email": forms.EmailInput(attrs={"placeholder": "you@example.com"}),
            "phone_number": forms.TextInput(
                attrs={"placeholder": "+256771234567"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _bootstrapize(self)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if (
            User.objects.filter(email__iexact=email)
            .exclude(pk=self.instance.pk)
            .exists()
        ):
            raise forms.ValidationError(
                "Another account already uses this email address."
            )
        return email

    def clean_phone_number(self):
        phone = self.cleaned_data.get("phone_number", "").strip()
        if phone and not UGANDA_PHONE_RE.match(phone):
            raise forms.ValidationError(
                "Enter a valid Ugandan number, e.g. +256771234567 or 0771234567."
            )
        return phone


class ResendVerificationForm(forms.Form):
    """Request a new verification link for an email address."""

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={"placeholder": "you@example.com"})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _bootstrapize(self)
