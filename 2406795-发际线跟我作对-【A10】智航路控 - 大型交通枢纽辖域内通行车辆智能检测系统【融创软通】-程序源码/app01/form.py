from django import forms
from django.core.validators import RegexValidator
from .models import User
from django.core.cache import cache

class registerform(forms.Form):
    username=forms.CharField(max_length=20,min_length=1,error_messages={
        'required':'请输入用户名',
        'max_length':'注意长度',
        'min——length':'注意长度'
    })
    email=forms.EmailField(error_messages={
        'required':'填写邮箱',
        'invalid':'格式错误'
    })
    verification_code=forms.CharField(max_length=4,min_length=4)
    password=forms.CharField(max_length=20,min_length=1)
    confirm_password=forms.CharField(max_length=20,min_length=1)
    def clean_email(self):
        email=self.cleaned_data.get('email')
        exits=User.objects.filter(email=email).exists()
        if exits:
            raise forms.ValidationError('邮箱已经被注册')
        return email
    def clean_verification_code(self):
        email=self.cleaned_data.get('email')
        clean_verification_code=self.cleaned_data.get('clean_verification_code')
        stored_captcha = cache.get(f"captcha_{email}")
        if not stored_captcha:
            raise forms.ValidationError('验证码已过期或无效')
        if clean_verification_code == stored_captcha:
            return clean_verification_code

class loginform(forms.Form):
    username = forms.CharField(max_length=20, min_length=1, error_messages={
        'required': '请输入用户名',
        'max_length': '注意长度',
        'min_length': '注意长度'
    })
    password=forms.CharField(max_length=20,min_length=5,error_messages={
        'max_length':'注意长度',
        'min_length':'注意长度'
    })
class forgot_passwordform(forms.Form):
    email = forms.EmailField(error_messages={
        'required': '请填写邮箱',
        'invalid': '邮箱格式错误',
    })
    verification_code=forms.CharField(max_length=4,min_length=4)

    def clean_verification_code(self):
        email = self.cleaned_data.get('email')
        clean_verification_code = self.cleaned_data.get('verification_code')
        stored_captcha = cache.get(f"captcha_{email}")
        if not stored_captcha:
            raise forms.ValidationError('验证码已过期或无效')
        if clean_verification_code == stored_captcha:
            return clean_verification_code
