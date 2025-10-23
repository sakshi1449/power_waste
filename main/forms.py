from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import (
    Suggestion, PowerConsumption, UserProfile, EnergyGoal, 
    EcoChallenge, Achievement, WasteDetection
)
from django.core.exceptions import ValidationError
import csv
import io

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    
    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "password1", "password2")
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        if commit:
            user.save()
        return user

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['bio', 'location', 'energy_goal', 'avatar']
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'energy_goal': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1'}),
            'avatar': forms.FileInput(attrs={'class': 'form-control'}),
        }

class PowerConsumptionForm(forms.ModelForm):
    class Meta:
        model = PowerConsumption
        fields = ['consumption', 'unit', 'device_type', 'location', 'cost_per_unit', 'notes', 'is_estimated']
        widgets = {
            'consumption': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'unit': forms.Select(attrs={'class': 'form-control'}),
            'device_type': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Air Conditioner, Refrigerator'}),
            'location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Living Room, Kitchen'}),
            'cost_per_unit': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'notes': forms.Textarea(attrs={'rows': 3, 'class': 'form-control', 'placeholder': 'Additional notes...'}),
            'is_estimated': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class CSVUploadForm(forms.Form):
    csv_file = forms.FileField(
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.csv'}),
        help_text="Upload a CSV file with columns: timestamp, consumption, unit, device_type, location, cost_per_unit, notes"
    )
    
    def clean_csv_file(self):
        file = self.cleaned_data['csv_file']
        if not file.name.endswith('.csv'):
            raise ValidationError('File must be a CSV file.')
        
        # Read and validate CSV content
        try:
            decoded_file = file.read().decode('utf-8')
            csv_reader = csv.DictReader(io.StringIO(decoded_file))
            
            required_columns = ['timestamp', 'consumption']
            if not csv_reader.fieldnames:
                raise ValidationError('CSV file appears to be empty.')
            
            missing_columns = [col for col in required_columns if col not in csv_reader.fieldnames]
            if missing_columns:
                raise ValidationError(f'Missing required columns: {", ".join(missing_columns)}')
            
            # Reset file pointer
            file.seek(0)
            
        except Exception as e:
            raise ValidationError(f'Error reading CSV file: {str(e)}')
        
        return file

class EnergyGoalForm(forms.ModelForm):
    class Meta:
        model = EnergyGoal
        fields = ['goal_type', 'target_consumption', 'start_date', 'end_date']
        widgets = {
            'goal_type': forms.Select(attrs={'class': 'form-control'}),
            'target_consumption': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'min': '0'}),
            'start_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'end_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        
        if start_date and end_date and start_date >= end_date:
            raise ValidationError('End date must be after start date.')
        
        return cleaned_data

class EcoChallengeForm(forms.ModelForm):
    class Meta:
        model = EcoChallenge
        fields = ['title', 'description', 'challenge_type', 'target_value', 'unit', 'start_date', 'end_date', 'reward_points']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'challenge_type': forms.Select(attrs={'class': 'form-control'}),
            'target_value': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'min': '0'}),
            'unit': forms.TextInput(attrs={'class': 'form-control'}),
            'start_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'end_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'reward_points': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
        }

class SuggestionForm(forms.ModelForm):
    class Meta:
        model = Suggestion
        fields = ['tip']
        widgets = {
            'tip': forms.Textarea(attrs={'rows': 3, 'class': 'form-control', 'placeholder': 'Share your energy-saving tip...'}),
        }

class WasteDetectionForm(forms.ModelForm):
    class Meta:
        model = WasteDetection
        fields = ['waste_type', 'severity', 'waste_amount', 'confidence_score', 'is_resolved']
        widgets = {
            'waste_type': forms.TextInput(attrs={'class': 'form-control'}),
            'severity': forms.Select(attrs={'class': 'form-control'}),
            'waste_amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'confidence_score': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', 'max': '1'}),
            'is_resolved': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class ReportGenerationForm(forms.Form):
    REPORT_TYPE_CHOICES = [
        ('monthly', 'Monthly Report'),
        ('weekly', 'Weekly Report'),
        ('yearly', 'Yearly Report'),
        ('custom', 'Custom Period'),
    ]
    
    report_type = forms.ChoiceField(
        choices=REPORT_TYPE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    start_date = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    end_date = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    include_charts = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    include_recommendations = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )

class ContactForm(forms.Form):
    name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control'}))
    subject = forms.CharField(max_length=200, widget=forms.TextInput(attrs={'class': 'form-control'}))
    message = forms.CharField(widget=forms.Textarea(attrs={'rows': 5, 'class': 'form-control'}))