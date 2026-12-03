from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import CitizenProfile

User = get_user_model()


class RegisterForm(UserCreationForm):
    full_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    phone = forms.CharField(max_length=20)
    address = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}))

    class Meta:
        model = User
        fields = ('full_name', 'email', 'phone', 'address', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(username__iexact=email).exists() or User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data['email']
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['full_name'].strip()
        if commit:
            user.save()
            CitizenProfile.objects.create(
                user=user,
                full_name=self.cleaned_data['full_name'].strip(),
                phone=self.cleaned_data['phone'].strip(),
                address=self.cleaned_data['address'].strip(),
            )
        return user


class EmailLoginForm(AuthenticationForm):
    username = forms.EmailField(label='Email address')

    def clean_username(self):
        return self.cleaned_data['username'].strip().lower()


class ProfileForm(forms.ModelForm):
    class Meta:
        model = CitizenProfile
        fields = ('full_name', 'phone', 'address')
        widgets = {'address': forms.Textarea(attrs={'rows': 3})}


class ReviewForm(forms.Form):
    status = forms.ChoiceField(choices=(('approved', 'Approve application'), ('rejected', 'Reject application')))
    remarks = forms.CharField(widget=forms.Textarea(attrs={'rows': 4}), required=True, max_length=1000)
