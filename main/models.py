from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
import uuid

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    bio = models.TextField(max_length=500, blank=True)
    location = models.CharField(max_length=100, blank=True)
    energy_goal = models.FloatField(default=1000, help_text="Monthly energy consumption goal in kWh")
    utility_rate_per_kwh = models.FloatField(default=10.5, help_text="Utility rate in ₹ per kWh")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username}'s Profile"

class PowerConsumption(models.Model):
    SOURCE_CHOICES = [
        ('manual', 'Manual'),
        ('csv', 'CSV'),
        ('iot', 'IoT_Sensor'),
    ]
    UNIT_CHOICES = [
        ('kWh', 'Kilowatt Hours'),
        ('MWh', 'Megawatt Hours'),
        ('Wh', 'Watt Hours'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    timestamp = models.DateTimeField(default=timezone.now)
    consumption = models.FloatField(validators=[MinValueValidator(0)])
    unit = models.CharField(max_length=3, choices=UNIT_CHOICES, default='kWh')
    device_type = models.CharField(max_length=100, blank=True)
    location = models.CharField(max_length=100, blank=True)
    cost_per_unit = models.FloatField(default=0.12, help_text="Cost per unit in USD")
    notes = models.TextField(blank=True)
    is_estimated = models.BooleanField(default=False)
    source_type = models.CharField(max_length=10, choices=SOURCE_CHOICES, default='manual')
    is_phantom_anomaly = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"{self.user.username} - {self.consumption} {self.unit} at {self.timestamp}"
    
    @property
    def total_cost(self):
        return self.consumption * self.cost_per_unit

class WasteDetection(models.Model):
    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    consumption = models.ForeignKey(PowerConsumption, on_delete=models.CASCADE)
    waste_type = models.CharField(max_length=100)
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES)
    waste_amount = models.FloatField(help_text="Estimated waste in kWh")
    confidence_score = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(1)])
    detected_at = models.DateTimeField(auto_now_add=True)
    is_resolved = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.waste_type} - {self.severity} severity"

class EnergyGoal(models.Model):
    GOAL_TYPES = [
        ('monthly', 'Monthly'),
        ('weekly', 'Weekly'),
        ('daily', 'Daily'),
        ('yearly', 'Yearly'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    goal_type = models.CharField(max_length=10, choices=GOAL_TYPES)
    target_consumption = models.FloatField(validators=[MinValueValidator(0)])
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.goal_type} goal: {self.target_consumption} kWh"

class Achievement(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField()
    icon = models.CharField(max_length=50, default='🏆')
    requirement = models.CharField(max_length=200)
    points = models.IntegerField(default=10)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return self.name

class UserAchievement(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE)
    earned_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'achievement']
    
    def __str__(self):
        return f"{self.user.username} earned {self.achievement.name}"

class EcoChallenge(models.Model):
    CHALLENGE_TYPES = [
        ('energy_saving', 'Energy Saving'),
        ('waste_reduction', 'Waste Reduction'),
        ('sustainability', 'Sustainability'),
        ('community', 'Community'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    challenge_type = models.CharField(max_length=20, choices=CHALLENGE_TYPES)
    target_value = models.FloatField()
    unit = models.CharField(max_length=20)
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    reward_points = models.IntegerField(default=50)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    
    def __str__(self):
        return self.title

class ChallengeParticipation(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    challenge = models.ForeignKey(EcoChallenge, on_delete=models.CASCADE)
    progress = models.FloatField(default=0)
    joined_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        unique_together = ['user', 'challenge']
    
    def __str__(self):
        return f"{self.user.username} - {self.challenge.title}"

class Suggestion(models.Model):
    tip = models.CharField(max_length=200)
    approved = models.BooleanField(default=False)
    submitted_by = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    votes = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.tip

class EnergyReport(models.Model):
    REPORT_TYPES = [
        ('monthly', 'Monthly'),
        ('weekly', 'Weekly'),
        ('yearly', 'Yearly'),
        ('custom', 'Custom Period'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    report_type = models.CharField(max_length=10, choices=REPORT_TYPES)
    start_date = models.DateField()
    end_date = models.DateField()
    total_consumption = models.FloatField()
    total_cost = models.FloatField()
    waste_detected = models.IntegerField(default=0)
    efficiency_score = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    generated_at = models.DateTimeField(auto_now_add=True)
    file_path = models.CharField(max_length=500, blank=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.report_type} report ({self.start_date} to {self.end_date})"
