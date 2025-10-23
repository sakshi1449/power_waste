from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.core.paginator import Paginator
from django.db.models import Sum, Avg, Count, Q
from django.utils import timezone
from datetime import datetime, timedelta
import csv
import json
import io
from decimal import Decimal
from django.core import signing

try:
    # Optional PDF dependency; added in requirements.txt
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
except Exception:
    canvas = None

from .models import (
    Suggestion, PowerConsumption, UserProfile, EnergyGoal, 
    EcoChallenge, Achievement, UserAchievement, ChallengeParticipation,
    WasteDetection, EnergyReport
)
from .forms import (
    CustomUserCreationForm, UserProfileForm, PowerConsumptionForm, 
    CSVUploadForm, EnergyGoalForm, EcoChallengeForm, SuggestionForm,
    WasteDetectionForm, ReportGenerationForm, ContactForm
)

def home(request):
    """Enhanced home page with statistics and features overview"""
    if request.user.is_authenticated:
        # Get user's recent consumption data
        recent_consumption = PowerConsumption.objects.filter(user=request.user)[:5]
        total_consumption = PowerConsumption.objects.filter(user=request.user).aggregate(
            total=Sum('consumption')
        )['total'] or 0
        
        # Get active goals
        active_goals = EnergyGoal.objects.filter(user=request.user, is_active=True)
        
        # Get recent achievements
        recent_achievements = UserAchievement.objects.filter(user=request.user)[:3]
        
        context = {
            'recent_consumption': recent_consumption,
            'total_consumption': total_consumption,
            'active_goals': active_goals,
            'recent_achievements': recent_achievements,
        }
    else:
        context = {}
    
    return render(request, 'home.html', context)

def register(request):
    """User registration view"""
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Create user profile
            UserProfile.objects.create(user=user)
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password1')
            user = authenticate(username=username, password=password)
            login(request, user)
            messages.success(request, f'Welcome {username}! Your account has been created successfully.')
            return redirect('dashboard')
    else:
        form = CustomUserCreationForm()
    return render(request, 'register.html', {'form': form})

@login_required
def dashboard(request):
    """Main dashboard with analytics and charts"""
    user = request.user
    
    # Get consumption data for the last 30 days
    thirty_days_ago = timezone.now() - timedelta(days=30)
    recent_consumption = PowerConsumption.objects.filter(
        user=user, 
        timestamp__gte=thirty_days_ago
    ).order_by('timestamp')
    
    # Calculate statistics
    total_consumption = recent_consumption.aggregate(total=Sum('consumption'))['total'] or 0
    total_cost = sum(c.total_cost for c in recent_consumption)
    avg_daily = total_consumption / 30 if total_consumption else 0
    
    # Get waste detections
    waste_detections = WasteDetection.objects.filter(
        consumption__user=user,
        is_resolved=False
    ).order_by('-detected_at')[:5]
    
    # Get active challenges
    active_challenges = EcoChallenge.objects.filter(
        is_active=True,
        end_date__gte=timezone.now()
    )[:3]
    
    # Get user achievements
    user_achievements = UserAchievement.objects.filter(user=user)[:5]
    
    # Get energy goals progress
    current_month = timezone.now().replace(day=1)
    monthly_goal = EnergyGoal.objects.filter(
        user=user,
        goal_type='monthly',
        start_date__lte=current_month,
        end_date__gte=current_month,
        is_active=True
    ).first()
    
    monthly_consumption = PowerConsumption.objects.filter(
        user=user,
        timestamp__gte=current_month
    ).aggregate(total=Sum('consumption'))['total'] or 0
    
    goal_progress = 0
    if monthly_goal:
        goal_progress = (monthly_consumption / monthly_goal.target_consumption) * 100
    
    # Phantom anomalies summary
    phantom_count = PowerConsumption.objects.filter(user=user, timestamp__gte=thirty_days_ago, is_phantom_anomaly=True).count()
    user_profile = UserProfile.objects.filter(user=user).first()
    utility_rate = (user_profile.utility_rate_per_kwh if user_profile else 10.5)
    phantom_cost_inr = phantom_count * 5 * utility_rate  # assume min 5 kWh per anomaly

    # Prepare chart data
    chart_data = []
    for consumption in recent_consumption:
        chart_data.append({
            'date': consumption.timestamp.strftime('%Y-%m-%d'),
            'consumption': float(consumption.consumption),
            'cost': float(consumption.total_cost)
        })
    
    context = {
        'total_consumption': total_consumption,
        'total_cost': total_cost,  # Interpret as INR based on user's utility rate input
        'avg_daily': avg_daily,
        'waste_detections': waste_detections,
        'active_challenges': active_challenges,
        'user_achievements': user_achievements,
        'monthly_goal': monthly_goal,
        'monthly_consumption': monthly_consumption,
        'goal_progress': min(goal_progress, 100),
        'chart_data': json.dumps(chart_data),
        'phantom_count': phantom_count,
        'phantom_cost_inr': round(float(phantom_cost_inr), 2),
    }
    
    return render(request, 'dashboard.html', context)

@login_required
def add_consumption(request):
    """Add new power consumption entry"""
    if request.method == 'POST':
        form = PowerConsumptionForm(request.POST)
        if form.is_valid():
            consumption = form.save(commit=False)
            consumption.user = request.user
            consumption.source_type = 'manual'
            consumption.save()
            
            # Check for waste patterns
            detect_waste_patterns(consumption)
            
            messages.success(request, 'Power consumption data added successfully!')
            return redirect('consumption_list')
    else:
        form = PowerConsumptionForm()
    
    return render(request, 'add_consumption.html', {'form': form})

@login_required
def upload_csv(request):
    """Upload and process CSV file"""
    if request.method == 'POST':
        form = CSVUploadForm(request.POST, request.FILES)
        if form.is_valid():
            csv_file = form.cleaned_data['csv_file']
            decoded_file = csv_file.read().decode('utf-8')
            csv_reader = csv.DictReader(io.StringIO(decoded_file))
            
            imported_count = 0
            for row in csv_reader:
                try:
                    # Basic validation: require at least Date/Usage
                    if 'timestamp' not in row or 'consumption' not in row:
                        raise ValueError('Please include timestamp and consumption columns')
                    consumption = PowerConsumption.objects.create(
                        user=request.user,
                        consumption=float(row['consumption']),
                        unit=row.get('unit', 'kWh'),
                        device_type=row.get('device_type', ''),
                        location=row.get('location', ''),
                        cost_per_unit=float(row.get('cost_per_unit', 0.12)),
                        notes=row.get('notes', ''),
                        timestamp=datetime.strptime(row['timestamp'], '%Y-%m-%d %H:%M:%S'),
                        source_type='csv'
                    )
                    detect_waste_patterns(consumption)
                    imported_count += 1
                except Exception as e:
                    messages.error(request, f'Error importing row: {str(e)}')
                    continue
            
            messages.success(request, f'Successfully imported {imported_count} records!')
            return redirect('consumption_list')
    else:
        form = CSVUploadForm()
    
    return render(request, 'upload_csv.html', {'form': form})

@login_required
def consumption_list(request):
    """List all consumption entries with pagination"""
    consumptions = PowerConsumption.objects.filter(user=request.user).order_by('-timestamp')
    
    paginator = Paginator(consumptions, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'consumption_list.html', {'page_obj': page_obj})

@login_required
def analytics(request):
    """Advanced analytics and insights"""
    user = request.user
    
    # Get data for different time periods
    now = timezone.now()
    last_week = now - timedelta(days=7)
    last_month = now - timedelta(days=30)
    last_year = now - timedelta(days=365)
    
    # Weekly data
    weekly_qs = PowerConsumption.objects.filter(
        user=user,
        timestamp__gte=last_week
    ).order_by('timestamp__date')
    weekly_map = {}
    for c in weekly_qs:
        d = c.timestamp.date()
        if d not in weekly_map:
            weekly_map[d] = {'timestamp__date': d, 'total_consumption': 0.0, 'total_cost': 0.0}
        weekly_map[d]['total_consumption'] += float(c.consumption)
        weekly_map[d]['total_cost'] += float(c.total_cost)
    weekly_data = sorted(weekly_map.values(), key=lambda x: x['timestamp__date'])
    
    # Monthly data
    monthly_data = PowerConsumption.objects.filter(
        user=user,
        timestamp__gte=last_month
    ).extra(select={'month': "strftime('%%Y-%%m', timestamp)"}).values('month').annotate(
        total_consumption=Sum('consumption')
    ).order_by('month')
    
    # Device breakdown
    device_breakdown = PowerConsumption.objects.filter(
        user=user,
        timestamp__gte=last_month
    ).values('device_type').annotate(
        total_consumption=Sum('consumption'),
        count=Count('id')
    ).order_by('-total_consumption')
    
    # Location breakdown
    location_breakdown = PowerConsumption.objects.filter(
        user=user,
        timestamp__gte=last_month
    ).values('location').annotate(
        total_consumption=Sum('consumption')
    ).order_by('-total_consumption')
    
    # Waste analysis
    waste_summary = WasteDetection.objects.filter(
        consumption__user=user
    ).values('severity').annotate(
        count=Count('id'),
        total_waste=Sum('waste_amount')
    )
    
    context = {
        'weekly_data': list(weekly_data),
        'monthly_data': list(monthly_data),
        'device_breakdown': list(device_breakdown),
        'location_breakdown': list(location_breakdown),
        'waste_summary': list(waste_summary),
    }
    
    return render(request, 'analytics.html', context)

@login_required
def waste_detection(request):
    """Waste detection and management"""
    user = request.user
    waste_detections = WasteDetection.objects.filter(
        consumption__user=user
    ).order_by('-detected_at')
    
    paginator = Paginator(waste_detections, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'waste_detection.html', {'page_obj': page_obj})

@login_required
def goals(request):
    """Energy goals management"""
    user = request.user
    goals = EnergyGoal.objects.filter(user=user).order_by('-created_at')
    
    if request.method == 'POST':
        form = EnergyGoalForm(request.POST)
        if form.is_valid():
            goal = form.save(commit=False)
            goal.user = user
            goal.save()
            messages.success(request, 'Energy goal created successfully!')
            return redirect('goals')
    else:
        form = EnergyGoalForm()
    
    return render(request, 'goals.html', {'goals': goals, 'form': form})

@login_required
def challenges(request):
    """Eco challenges and leaderboard"""
    active_challenges = EcoChallenge.objects.filter(
        is_active=True,
        end_date__gte=timezone.now()
    ).order_by('-start_date')
    
    # Get user's participations
    user_participations = ChallengeParticipation.objects.filter(
        user=request.user,
        challenge__in=active_challenges
    )
    
    # Leaderboard for each challenge
    leaderboards = {}
    for challenge in active_challenges:
        participants = ChallengeParticipation.objects.filter(
            challenge=challenge
        ).order_by('-progress')[:10]
        leaderboards[challenge.id] = participants
    
    if request.method == 'POST':
        challenge_id = request.POST.get('challenge_id')
        if challenge_id:
            challenge = get_object_or_404(EcoChallenge, id=challenge_id)
            participation, created = ChallengeParticipation.objects.get_or_create(
                user=request.user,
                challenge=challenge
            )
            if created:
                messages.success(request, f'Joined challenge: {challenge.title}')
            else:
                messages.info(request, 'You are already participating in this challenge')
            return redirect('challenges')
    
    context = {
        'active_challenges': active_challenges,
        'user_participations': user_participations,
        'leaderboards': leaderboards,
    }
    
    return render(request, 'challenges.html', context)

@login_required
def achievements(request):
    """User achievements and badges"""
    user = request.user
    user_achievements = UserAchievement.objects.filter(user=user).order_by('-earned_at')
    all_achievements = Achievement.objects.filter(is_active=True)
    
    # Calculate user's total points
    total_points = sum(ua.achievement.points for ua in user_achievements)
    
    context = {
        'user_achievements': user_achievements,
        'all_achievements': all_achievements,
        'total_points': total_points,
    }
    
    return render(request, 'achievements.html', context)

@login_required
def reports(request):
    """Generate and download reports"""
    if request.method == 'POST':
        form = ReportGenerationForm(request.POST)
        if form.is_valid():
            report_type = form.cleaned_data['report_type']
            start_date = form.cleaned_data['start_date']
            end_date = form.cleaned_data['end_date']
            include_charts = form.cleaned_data['include_charts']
            include_recommendations = form.cleaned_data['include_recommendations']
            
            # Generate report
            report_data = generate_report(
                request.user, report_type, start_date, end_date,
                include_charts, include_recommendations
            )
            
            # Create report record
            report = EnergyReport.objects.create(
                user=request.user,
                report_type=report_type,
                start_date=start_date,
                end_date=end_date,
                total_consumption=report_data['total_consumption'],
                total_cost=report_data['total_cost'],
                waste_detected=report_data['waste_detected'],
                efficiency_score=report_data['efficiency_score']
            )
            
            return render(request, 'report_view.html', {
                'report': report,
                'report_data': report_data
            })
    else:
        form = ReportGenerationForm()
    
    # Get user's previous reports
    previous_reports = EnergyReport.objects.filter(user=request.user).order_by('-generated_at')
    
    return render(request, 'reports.html', {
        'form': form,
        'previous_reports': previous_reports
    })

@login_required
def scorecard(request):
    user = request.user
    now = timezone.now()
    start_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    phantom_qs = PowerConsumption.objects.filter(user=user, timestamp__gte=start_month, is_phantom_anomaly=True)
    phantom_count = phantom_qs.count()
    profile = UserProfile.objects.filter(user=user).first()
    utility_rate = profile.utility_rate_per_kwh if profile else 10.5
    phantom_cost_inr = phantom_count * 5 * utility_rate
    efficiency_score = max(0, 100 - (phantom_count * 5))

    # Simple recommendations
    recommendations = []
    if phantom_count >= 3:
        recommendations.append('Switch to LED: Saves approximately ₹250/month')
        recommendations.append('Use smart plugs to schedule night-time shutoff')
    if efficiency_score < 80:
        recommendations.append('Aim for a 10% weekly reduction challenge')
    if not recommendations:
        recommendations.append('Great job! Maintain your current habits to keep savings high')

    # latest report id for PDF link if exists
    report = EnergyReport.objects.filter(user=user).order_by('-generated_at').first()
    report_id = report.id if report else 0

    return render(request, 'scorecard.html', {
        'phantom_count': phantom_count,
        'phantom_cost_inr': round(float(phantom_cost_inr), 2),
        'potential_savings': round(float(phantom_cost_inr), 2),
        'efficiency_score': efficiency_score,
        'recommendations': recommendations,
        'report_id': report_id,
    })

def tips(request):
    """Energy saving tips and suggestions"""
    approved_tips = Suggestion.objects.filter(approved=True).order_by('-votes', '-created_at')
    
    paginator = Paginator(approved_tips, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'tips.html', {'page_obj': page_obj})

def suggest(request):
    """Submit energy saving suggestions"""
    if request.method == 'POST':
        form = SuggestionForm(request.POST)
        if form.is_valid():
            suggestion = form.save(commit=False)
            if request.user.is_authenticated:
                suggestion.submitted_by = request.user
            suggestion.save()
            messages.success(request, 'Thank you for your suggestion! It will be reviewed and may be featured on our tips page.')
            return redirect('tips')
    else:
        form = SuggestionForm()
    
    return render(request, 'suggest.html', {'form': form})

def stats(request):
    """Global statistics and environmental impact"""
    # Calculate global statistics
    total_users = User.objects.count()
    total_consumption = PowerConsumption.objects.aggregate(total=Sum('consumption'))['total'] or 0
    total_waste_detected = WasteDetection.objects.count()
    total_suggestions = Suggestion.objects.filter(approved=True).count()
    
    # Environmental impact calculations
    co2_saved = total_consumption * 0.4  # Approximate CO2 saved per kWh
    trees_equivalent = co2_saved / 48  # Approximate trees equivalent
    
    context = {
        'total_users': total_users,
        'total_consumption': total_consumption,
        'total_waste_detected': total_waste_detected,
        'total_suggestions': total_suggestions,
        'co2_saved': co2_saved,
        'trees_equivalent': trees_equivalent,
    }
    
    return render(request, 'stats.html', context)

def contact(request):
    """Contact form"""
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            # In a real application, you would send an email here
            messages.success(request, 'Thank you for your message! We will get back to you soon.')
            return redirect('home')
    else:
        form = ContactForm()
    
    return render(request, 'contact.html', {'form': form})

# Helper functions

def detect_waste_patterns(consumption):
    """Detect potential waste patterns in consumption data"""
    user = consumption.user
    
    # Get recent consumption data for comparison
    recent_data = PowerConsumption.objects.filter(
        user=user,
        timestamp__gte=consumption.timestamp - timedelta(days=7),
        timestamp__lt=consumption.timestamp
    )
    
    # Phantom power detection: non-peak 1am-5am usage over threshold (default 5 kWh)
    hour = consumption.timestamp.hour
    if 1 <= hour <= 5 and consumption.consumption >= 5:
        consumption.is_phantom_anomaly = True
        consumption.save(update_fields=['is_phantom_anomaly'])
        WasteDetection.objects.create(
            consumption=consumption,
            waste_type='Phantom Power Anomaly',
            severity='medium',
            waste_amount=consumption.consumption,
            confidence_score=0.7
        )

    if recent_data.exists():
        avg_consumption = recent_data.aggregate(avg=Avg('consumption'))['avg']

        # Unusually high consumption spike
        if avg_consumption and consumption.consumption > avg_consumption * 1.5:
            WasteDetection.objects.create(
                consumption=consumption,
                waste_type='High Consumption Spike',
                severity='high',
                waste_amount=max(consumption.consumption - avg_consumption, 0),
                confidence_score=0.8
            )

        # Continuous above-average usage
        if avg_consumption and consumption.consumption > avg_consumption * 1.2:
            WasteDetection.objects.create(
                consumption=consumption,
                waste_type='Above Average Consumption',
                severity='medium',
                waste_amount=max(consumption.consumption - avg_consumption, 0),
                confidence_score=0.6
            )

        # Lifestyle/time-of-day pattern: unusual night usage (22:00-06:00)
        hour = consumption.timestamp.hour
        is_night = hour >= 22 or hour < 6
        if is_night:
            night_avg = recent_data.filter(
                timestamp__hour__gte=22
            ).aggregate(avg=Avg('consumption'))['avg'] or 0
            night_avg_early = recent_data.filter(
                timestamp__hour__lt=6
            ).aggregate(avg=Avg('consumption'))['avg'] or 0
            baseline = max(night_avg, night_avg_early, 0.01)
            if consumption.consumption > baseline * 1.7 and consumption.consumption > (avg_consumption or 0):
                WasteDetection.objects.create(
                    consumption=consumption,
                    waste_type='Night-time Spike – possible idle appliance (e.g., AC left on)',
                    severity='high',
                    waste_amount=max(consumption.consumption - baseline, 0),
                    confidence_score=0.75
                )

        # Weekend anomaly compared to weekdays
        weekday = consumption.timestamp.weekday()  # 0=Mon ... 6=Sun
        if weekday >= 5:  # Sat/Sun
            weekday_avg = PowerConsumption.objects.filter(
                user=user,
                timestamp__lt=consumption.timestamp,
                timestamp__gte=consumption.timestamp - timedelta(days=30),
                timestamp__week_day__in=[2,3,4,5,6]  # Tue-Sat in SQLite may vary; use fallback below
            ).aggregate(avg=Avg('consumption'))['avg']
            # Fallback simple baseline
            weekday_avg = weekday_avg or (avg_consumption or 0)
            if weekday_avg and consumption.consumption > weekday_avg * 1.6:
                WasteDetection.objects.create(
                    consumption=consumption,
                    waste_type='Weekend Anomaly – higher than weekday baseline',
                    severity='medium',
                    waste_amount=max(consumption.consumption - weekday_avg, 0),
                    confidence_score=0.6
                )

def generate_report(user, report_type, start_date, end_date, include_charts, include_recommendations):
    """Generate comprehensive energy report"""
    consumptions = PowerConsumption.objects.filter(
        user=user,
        timestamp__date__gte=start_date,
        timestamp__date__lte=end_date
    )
    
    total_consumption = consumptions.aggregate(total=Sum('consumption'))['total'] or 0
    total_cost = sum(c.total_cost for c in consumptions)
    
    waste_detections = WasteDetection.objects.filter(
        consumption__in=consumptions
    )
    
    waste_detected = waste_detections.count()
    total_waste = waste_detections.aggregate(total=Sum('waste_amount'))['total'] or 0
    
    # Calculate efficiency score (0-100)
    efficiency_score = max(0, 100 - (total_waste / total_consumption * 100)) if total_consumption > 0 else 100
    
    return {
        'total_consumption': total_consumption,
        'total_cost': total_cost,
        'waste_detected': waste_detected,
        'total_waste': total_waste,
        'efficiency_score': efficiency_score,
        'consumptions': consumptions,
        'waste_detections': waste_detections,
    }


# API endpoints and utilities

def _estimate_co2_kg(consumption_kwh: float, grid_factor_kg_per_kwh: float = 0.7) -> float:
    try:
        return max(consumption_kwh, 0.0) * max(grid_factor_kg_per_kwh, 0.0)
    except Exception:
        return 0.0


@login_required
def api_dashboard_metrics(request):
    user = request.user
    thirty_days_ago = timezone.now() - timedelta(days=30)
    recent = PowerConsumption.objects.filter(user=user, timestamp__gte=thirty_days_ago)
    total_consumption = recent.aggregate(total=Sum('consumption'))['total'] or 0
    total_cost = sum(c.total_cost for c in recent)
    avg_daily = total_consumption / 30 if total_consumption else 0
    waste_open = WasteDetection.objects.filter(consumption__user=user, is_resolved=False).count()
    return JsonResponse({
        'totalConsumption': round(float(total_consumption), 2),
        'totalCost': round(float(total_cost), 2),
        'avgDaily': round(float(avg_daily), 2),
        'wasteDetected': waste_open,
    })


@login_required
def api_waste_alerts(request):
    alerts = WasteDetection.objects.filter(consumption__user=request.user).order_by('-detected_at')[:10]
    data = []
    for a in alerts:
        data.append({
            'waste_type': a.waste_type,
            'severity': a.severity,
            'waste_amount': round(float(a.waste_amount), 2),
            'device_type': a.consumption.device_type or 'General',
            'detected_at': a.detected_at.isoformat(),
        })
    return JsonResponse({'alerts': data})


@login_required
def api_impact(request):
    """Instant impact calculator: cost and CO2 for a single entry (manual or file)."""
    try:
        if request.method == 'POST':
            body = json.loads(request.body.decode('utf-8')) if request.body else {}
        else:
            body = request.GET

        consumption = float(body.get('consumption', 0))
        unit = body.get('unit', 'kWh')
        # Treat cost_per_unit as INR/kWh
        cost_per_unit = float(body.get('cost_per_unit', 10.5))
        grid_factor = float(body.get('grid_factor', 0.7))  # kg CO2 per kWh default

        # Normalize to kWh
        unit_factors = {'Wh': 1/1000.0, 'kWh': 1.0, 'MWh': 1000.0}
        kwh = consumption * unit_factors.get(unit, 1.0)

        cost = kwh * cost_per_unit
        co2_kg = _estimate_co2_kg(kwh, grid_factor)

        # Simple what-if scenarios
        led_saving_pct = 0.15
        led_cost = (kwh * (1 - led_saving_pct)) * cost_per_unit
        led_co2 = _estimate_co2_kg(kwh * (1 - led_saving_pct), grid_factor)

        return JsonResponse({
            'kwh': round(kwh, 3),
            'cost': round(cost, 2),  # INR
            'co2_kg': round(co2_kg, 2),
            'what_if': {
                'swap_led': {
                    'cost': round(led_cost, 2),  # INR
                    'co2_kg': round(led_co2, 2),
                    'savings_cost': round(cost - led_cost, 2),
                    'savings_co2_kg': round(co2_kg - led_co2, 2),
                }
            }
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


def report_pdf(request, report_id: int):
    """Generate a simple PDF for a report on demand."""
    if canvas is None:
        return HttpResponse('PDF generation dependency not available', status=501)

    report = get_object_or_404(EnergyReport, id=report_id)
    # Auth: allow owner or valid signed token via share link
    token = request.GET.get('token')
    if not (request.user.is_authenticated and request.user == report.user):
        if not token:
            return HttpResponse(status=403)
        try:
            data = signing.loads(token, max_age=60 * 60 * 24 * 30)  # 30 days
            if data.get('report_id') != report.id:
                return HttpResponse(status=403)
        except Exception:
            return HttpResponse(status=403)

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    y = height - 20 * mm
    p.setFont('Helvetica-Bold', 16)
    p.drawString(20 * mm, y, f"Energy Report – {report.user.username}")
    y -= 10 * mm
    p.setFont('Helvetica', 12)
    p.drawString(20 * mm, y, f"Period: {report.start_date} to {report.end_date}")
    y -= 8 * mm
    p.drawString(20 * mm, y, f"Total Consumption: {round(report.total_consumption, 2)} kWh")
    y -= 8 * mm
    p.drawString(20 * mm, y, f"Total Cost: ${round(report.total_cost, 2)}")
    y -= 8 * mm
    p.drawString(20 * mm, y, f"Waste Incidents: {report.waste_detected}")
    y -= 8 * mm
    p.drawString(20 * mm, y, f"Efficiency Score: {round(report.efficiency_score, 1)} / 100")

    p.showPage()
    p.save()
    buffer.seek(0)
    response = HttpResponse(buffer.read(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="report_{report.id}.pdf"'
    return response


@login_required
def report_share_link(request, report_id: int):
    report = get_object_or_404(EnergyReport, id=report_id, user=request.user)
    token = signing.dumps({'report_id': report.id})
    link = request.build_absolute_uri(f"/report/pdf/{report.id}/?token={token}")
    return JsonResponse({'shareable_link': link})


@login_required
def api_iot_ingest(request):
    """Stub endpoint for future IoT ingestion. Accepts batch JSON records."""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    try:
        payload = json.loads(request.body.decode('utf-8'))
        records = payload if isinstance(payload, list) else payload.get('records', [])
        created = 0
        for r in records:
            try:
                consumption = float(r.get('consumption', 0))
                if consumption < 0:
                    continue
                ts = r.get('timestamp')
                timestamp = datetime.fromisoformat(ts) if ts else timezone.now()
                pc = PowerConsumption.objects.create(
                    user=request.user,
                    timestamp=timestamp,
                    consumption=consumption,
                    unit=r.get('unit', 'kWh'),
                    device_type=r.get('device_type', ''),
                    location=r.get('location', ''),
                    cost_per_unit=float(r.get('cost_per_unit', 0.12)),
                    notes=r.get('notes', ''),
                    is_estimated=bool(r.get('is_estimated', False)),
                )
                detect_waste_patterns(pc)
                created += 1
            except Exception:
                continue
        return JsonResponse({'status': 'ok', 'created': created})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@login_required
def api_chat(request):
    """Simple AI-like personalized assistant using user's data to craft tips."""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    try:
        payload = json.loads(request.body.decode('utf-8'))
        message = (payload.get('message') or '').strip()
        # Optional short history context; currently used to steer response tone
        history = payload.get('history') or []
        user = request.user

        now = timezone.now()
        last_30 = now - timedelta(days=30)
        consumptions = PowerConsumption.objects.filter(user=user, timestamp__gte=last_30)
        total_kwh = consumptions.aggregate(total=Sum('consumption'))['total'] or 0
        total_cost = sum(c.total_cost for c in consumptions)
        avg_kwh = consumptions.aggregate(avg=Avg('consumption'))['avg'] or 0

        # Recent night-time spikes
        night = consumptions.filter(timestamp__hour__gte=22) | consumptions.filter(timestamp__hour__lt=6)
        night_avg = night.aggregate(avg=Avg('consumption'))['avg'] or 0
        latest = consumptions.order_by('-timestamp').first()

        tips = []
        if latest:
            hr = latest.timestamp.hour
            if (hr >= 22 or hr < 6) and night_avg and latest.consumption > night_avg * 1.6:
                tips.append("Unusual spike during nights—did you leave your AC or a fan running?")

        # Device hotspots
        top_devices = consumptions.values('device_type').annotate(kwh=Sum('consumption')).order_by('-kwh')[:3]
        for d in top_devices:
            name = d['device_type'] or 'General'
            if d['kwh'] and d['kwh'] > (total_kwh * 0.2):
                tips.append(f"{name} is a major contributor. Consider scheduling or upgrading to efficient models.")

        # Goal progress
        start_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        goal = EnergyGoal.objects.filter(user=user, goal_type='monthly', start_date__lte=start_month, end_date__gte=start_month, is_active=True).first()
        if goal:
            month_kwh = PowerConsumption.objects.filter(user=user, timestamp__gte=start_month).aggregate(total=Sum('consumption'))['total'] or 0
            pct = (month_kwh / goal.target_consumption * 100) if goal.target_consumption else 0
            if pct >= 90:
                tips.append("You’re close to or above your monthly goal. Try a 10% reduction challenge this week.")
            else:
                tips.append(f"Progress toward monthly goal: {pct:.0f}% — keep it up!")

        # What-if LED suggestion
        led_saving_pct = 0.15
        hypothetical_savings_cost = total_cost * led_saving_pct
        tips.append(f"What-if: Swapping to LED/efficient devices could save about ${hypothetical_savings_cost:.2f} this month.")

        # If user asked a question, echo with context
        if message:
            if 'carbon' in message.lower() or 'co2' in message.lower():
                co2 = _estimate_co2_kg(total_kwh)
                tips.append(f"Estimated CO₂ for your last 30 days: {co2:.1f} kg.")
            if 'cost' in message.lower() or 'bill' in message.lower():
                tips.append(f"Estimated bill impact for last 30 days: ${total_cost:.2f}.")

        response = {
            'summary': {
                'last_30_kwh': round(float(total_kwh), 2),
                'last_30_cost': round(float(total_cost), 2),
                'avg_entry_kwh': round(float(avg_kwh), 2),
            },
            'tips': tips[:5] or ["I’m here to help analyze your usage. Ask me about night spikes or savings."]
        }
        return JsonResponse(response)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)
