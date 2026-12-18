from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import User, Community, WaterPoint, MaintenanceReport, MaintenanceTask, Inspection


class RegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=50, required=True)
    last_name = forms.CharField(max_length=50, required=True)
    email = forms.EmailField(required=True)
    phone = forms.CharField(max_length=20, required=False)
    community = forms.ModelChoiceField(queryset=Community.objects.all(), required=False)

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'phone', 'community', 'password1', 'password2']


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone', 'community']


class AdminUserForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'phone', 'role', 'community', 'is_active']


class CommunityForm(forms.ModelForm):
    class Meta:
        model = Community
        fields = ['name', 'county', 'sub_county', 'description']


class WaterPointForm(forms.ModelForm):
    class Meta:
        model = WaterPoint
        fields = ['name', 'water_point_type', 'community', 'location_description', 'description', 'status', 'manager']

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        self.fields['manager'].queryset = User.objects.filter(role__in=[User.ROLE_MANAGER, User.ROLE_ADMIN])
        if user and user.is_manager:
            self.fields['manager'].initial = user
            self.fields['manager'].queryset = User.objects.filter(pk=user.pk)


class MaintenanceReportForm(forms.ModelForm):
    class Meta:
        model = MaintenanceReport
        fields = ['water_point', 'category', 'description', 'photo']
        widgets = {'description': forms.Textarea(attrs={'rows': 4})}


class ReportReviewForm(forms.ModelForm):
    class Meta:
        model = MaintenanceReport
        fields = ['status', 'manager_notes']
        widgets = {'manager_notes': forms.Textarea(attrs={'rows': 3})}


class MaintenanceTaskForm(forms.ModelForm):
    class Meta:
        model = MaintenanceTask
        fields = ['assigned_to', 'priority', 'instructions']
        widgets = {'instructions': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['assigned_to'].queryset = User.objects.filter(role=User.ROLE_TECHNICIAN)


class TaskUpdateForm(forms.ModelForm):
    class Meta:
        model = MaintenanceTask
        fields = ['status', 'resolution_notes', 'completion_photo']
        widgets = {'resolution_notes': forms.Textarea(attrs={'rows': 4})}


class InspectionForm(forms.ModelForm):
    class Meta:
        model = Inspection
        fields = ['water_point', 'inspection_date', 'condition', 'operational_status', 'findings', 'recommended_actions', 'photo']
        widgets = {
            'inspection_date': forms.DateInput(attrs={'type': 'date'}),
            'findings': forms.Textarea(attrs={'rows': 3}),
            'recommended_actions': forms.Textarea(attrs={'rows': 3}),
        }
