from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from .models import (
    UserProfile, PowerConsumption, WasteDetection, EnergyGoal,
    Achievement, UserAchievement, EcoChallenge, ChallengeParticipation,
    Suggestion, EnergyReport
)

# Unregister the default User admin
admin.site.unregister(User)

# Custom User admin with profile inline
class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile'

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    inlines = (UserProfileInline,)
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'date_joined')
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'date_joined')

@admin.register(PowerConsumption)
class PowerConsumptionAdmin(admin.ModelAdmin):
    list_display = ('user', 'timestamp', 'consumption', 'unit', 'device_type', 'location', 'total_cost', 'is_estimated')
    list_filter = ('unit', 'device_type', 'location', 'is_estimated', 'timestamp')
    search_fields = ('user__username', 'device_type', 'location', 'notes')
    date_hierarchy = 'timestamp'
    ordering = ('-timestamp',)
    readonly_fields = ('id', 'created_at')
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'timestamp', 'consumption', 'unit')
        }),
        ('Device Details', {
            'fields': ('device_type', 'location', 'cost_per_unit', 'total_cost')
        }),
        ('Additional Info', {
            'fields': ('notes', 'is_estimated', 'id', 'created_at')
        }),
    )

@admin.register(WasteDetection)
class WasteDetectionAdmin(admin.ModelAdmin):
    list_display = ('consumption', 'waste_type', 'severity', 'waste_amount', 'confidence_score', 'detected_at', 'is_resolved')
    list_filter = ('severity', 'waste_type', 'is_resolved', 'detected_at')
    search_fields = ('waste_type', 'consumption__device_type', 'consumption__user__username')
    date_hierarchy = 'detected_at'
    ordering = ('-detected_at',)
    
    fieldsets = (
        ('Detection Details', {
            'fields': ('consumption', 'waste_type', 'severity', 'waste_amount', 'confidence_score')
        }),
        ('Status', {
            'fields': ('is_resolved', 'detected_at')
        }),
    )

@admin.register(EnergyGoal)
class EnergyGoalAdmin(admin.ModelAdmin):
    list_display = ('user', 'goal_type', 'target_consumption', 'start_date', 'end_date', 'is_active')
    list_filter = ('goal_type', 'is_active', 'start_date', 'end_date')
    search_fields = ('user__username',)
    date_hierarchy = 'start_date'
    ordering = ('-created_at',)

@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    list_display = ('name', 'icon', 'points', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name', 'description')
    ordering = ('name',)

@admin.register(UserAchievement)
class UserAchievementAdmin(admin.ModelAdmin):
    list_display = ('user', 'achievement', 'earned_at')
    list_filter = ('achievement', 'earned_at')
    search_fields = ('user__username', 'achievement__name')
    date_hierarchy = 'earned_at'
    ordering = ('-earned_at',)

@admin.register(EcoChallenge)
class EcoChallengeAdmin(admin.ModelAdmin):
    list_display = ('title', 'challenge_type', 'target_value', 'unit', 'start_date', 'end_date', 'is_active', 'created_by')
    list_filter = ('challenge_type', 'is_active', 'start_date', 'end_date')
    search_fields = ('title', 'description', 'created_by__username')
    date_hierarchy = 'start_date'
    ordering = ('-start_date',)
    
    fieldsets = (
        ('Challenge Details', {
            'fields': ('title', 'description', 'challenge_type', 'target_value', 'unit')
        }),
        ('Timeline', {
            'fields': ('start_date', 'end_date')
        }),
        ('Settings', {
            'fields': ('reward_points', 'is_active', 'created_by')
        }),
    )

@admin.register(ChallengeParticipation)
class ChallengeParticipationAdmin(admin.ModelAdmin):
    list_display = ('user', 'challenge', 'progress', 'joined_at', 'completed_at')
    list_filter = ('challenge', 'joined_at', 'completed_at')
    search_fields = ('user__username', 'challenge__title')
    date_hierarchy = 'joined_at'
    ordering = ('-joined_at',)

@admin.register(Suggestion)
class SuggestionAdmin(admin.ModelAdmin):
    list_display = ('tip', 'submitted_by', 'votes', 'approved', 'created_at')
    list_filter = ('approved', 'created_at')
    search_fields = ('tip', 'submitted_by__username')
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)
    
    fieldsets = (
        ('Suggestion', {
            'fields': ('tip', 'submitted_by', 'votes')
        }),
        ('Moderation', {
            'fields': ('approved', 'created_at')
        }),
    )

@admin.register(EnergyReport)
class EnergyReportAdmin(admin.ModelAdmin):
    list_display = ('user', 'report_type', 'start_date', 'end_date', 'total_consumption', 'total_cost', 'efficiency_score', 'generated_at')
    list_filter = ('report_type', 'generated_at')
    search_fields = ('user__username',)
    date_hierarchy = 'generated_at'
    ordering = ('-generated_at',)
    readonly_fields = ('generated_at',)
    
    fieldsets = (
        ('Report Details', {
            'fields': ('user', 'report_type', 'start_date', 'end_date')
        }),
        ('Statistics', {
            'fields': ('total_consumption', 'total_cost', 'waste_detected', 'efficiency_score')
        }),
        ('File', {
            'fields': ('file_path', 'generated_at')
        }),
    )

# Customize admin site
admin.site.site_header = "Power Waste Tracker Administration"
admin.site.site_title = "Power Waste Admin"
admin.site.index_title = "Welcome to Power Waste Tracker Administration"

