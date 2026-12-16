from django import forms
from .models import User


class LoginForm(forms.Form):
    username = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Username"
        })
    )

    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "Password"
        })
    )


class EmployeeForm(forms.ModelForm):

    class Meta:
        model = User

        fields = [
            "full_name",
            "username",
            "email",
            "password",
            "role",
            "is_active",
        ]

        widgets = {
            "password": forms.PasswordInput(attrs={
                "class": "form-control"
            })
        }