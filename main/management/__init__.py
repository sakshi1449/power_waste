from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import datetime, timedelta
import random
from main.models import (
    PowerConsumption, WasteDetection, Achievement, UserAchievement,
    EcoChallenge, EnergyGoal, Suggestion
)

class Command(BaseCommand):
    help = 'Populate the database with sample data for demonstration'

    def handle(self, *args, **options):
        self.stdout.write('Creating sample data...')
        
        # Create sample users
        users = self.create_sample_users()
        
        # Create sample power consumption data
        self.create_sample_consumption(users)
        
        # Create sample achievements
        achievements = self.create_sample_achievements()
        
        # Create sample challenges
        self.create_sample_challenges(users)
        
        # Create sample suggestions
        self.create_sample_suggestions()
        
        # Create sample goals
        self.create_sample_goals(users)
        
        self.stdout.write(
            self.style.SUCCESS('Successfully created sample data!')
        )

    def create_sample_users(self):
        """Create sample users"""
        users = []
        
        # Create demo user
        demo_user, created = User.objects.get_or_create(
            username='demo',
            defaults={
                'email': 'demo@powerwaste.com',
                'first_name': 'Demo',
                'last_name': 'User',
                'is_active': True
            }
        )
        if created:
            demo_user.set_password('demo123')
            demo_user.save()
        users.append(demo_user)
        
        # Create additional users
        for i in range(1, 6):
            username = f'user{i}'
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': f'{username}@example.com',
                    'first_name': f'User{i}',
                    'last_name': 'Test',
                    'is_active': True
                }
            )
            if created:
                user.set_password('password123')
                user.save()
            users.append(user)
        
        return users

    def create_sample_consumption(self, users):
        """Create sample power consumption data"""
        devices = ['Air Conditioner', 'Refrigerator', 'Lighting', 'Electronics', 'Water Heater', 'Dishwasher']
        locations = ['Living Room', 'Kitchen', 'Bedroom', 'Office', 'Bathroom', 'Garage']
        
        for user in users:
            # Create consumption data for the last 30 days
            for i in range(30):
                date = timezone.now() - timedelta(days=i)
                
                # Create 2-5 consumption entries per day
                for j in range(random.randint(2, 5)):
                    consumption = PowerConsumption.objects.create(
                        user=user,
                        timestamp=date + timedelta(hours=random.randint(0, 23), minutes=random.randint(0, 59)),
                        consumption=round(random.uniform(0.5, 50.0), 2),
                        unit='kWh',
                        device_type=random.choice(devices),
                        location=random.choice(locations),
                        cost_per_unit=round(random.uniform(0.08, 0.15), 3),
                        notes=f'Sample consumption entry {j+1}',
                        is_estimated=random.choice([True, False])
                    )
                    
                    # Create waste detection for some entries
                    if random.random() < 0.2:  # 20% chance of waste detection
                        WasteDetection.objects.create(
                            consumption=consumption,
                            waste_type=random.choice([
                                'High Consumption Spike',
                                'Above Average Consumption',
                                'Inefficient Device Usage',
                                'Peak Hour Usage',
                                'Standby Power Waste'
                            ]),
                            severity=random.choice(['low', 'medium', 'high']),
                            waste_amount=round(random.uniform(0.1, consumption.consumption * 0.3), 2),
                            confidence_score=round(random.uniform(0.5, 0.9), 2)
                        )

    def create_sample_achievements(self):
        """Create sample achievements"""
        achievements_data = [
            {
                'name': 'First Steps',
                'description': 'Added your first power consumption entry',
                'icon': '🎯',
                'points': 10
            },
            {
                'name': 'Data Collector',
                'description': 'Added 50 power consumption entries',
                'icon': '📊',
                'points': 25
            },
            {
                'name': 'Energy Saver',
                'description': 'Reduced consumption by 20% for a month',
                'icon': '💡',
                'points': 50
            },
            {
                'name': 'Waste Detective',
                'description': 'Identified and resolved 10 waste patterns',
                'icon': '🔍',
                'points': 30
            },
            {
                'name': 'Goal Achiever',
                'description': 'Achieved your monthly energy goal',
                'icon': '🏆',
                'points': 40
            },
            {
                'name': 'Eco Warrior',
                'description': 'Saved 1000 kWh of energy',
                'icon': '🌱',
                'points': 100
            }
        ]
        
        achievements = []
        for data in achievements_data:
            achievement, created = Achievement.objects.get_or_create(
                name=data['name'],
                defaults=data
            )
            achievements.append(achievement)
        
        return achievements

    def create_sample_challenges(self, users):
        """Create sample eco challenges"""
        challenges_data = [
            {
                'title': '30-Day Energy Challenge',
                'description': 'Reduce your daily energy consumption by 15% for 30 days',
                'challenge_type': 'energy_saving',
                'target_value': 15.0,
                'unit': '%',
                'reward_points': 100
            },
            {
                'title': 'Waste Reduction Week',
                'description': 'Identify and resolve at least 5 waste patterns this week',
                'challenge_type': 'waste_reduction',
                'target_value': 5.0,
                'unit': 'patterns',
                'reward_points': 75
            },
            {
                'title': 'Green Living Month',
                'description': 'Maintain an efficiency score above 85% for a month',
                'challenge_type': 'sustainability',
                'target_value': 85.0,
                'unit': '%',
                'reward_points': 150
            }
        ]
        
        for data in challenges_data:
            challenge, created = EcoChallenge.objects.get_or_create(
                title=data['title'],
                defaults={
                    **data,
                    'start_date': timezone.now(),
                    'end_date': timezone.now() + timedelta(days=30),
                    'created_by': random.choice(users)
                }
            )

    def create_sample_suggestions(self):
        """Create sample energy saving suggestions"""
        suggestions_data = [
            'Use LED bulbs instead of incandescent ones - they use 75% less energy',
            'Unplug electronics when not in use to avoid phantom power consumption',
            'Set your thermostat 2-3 degrees higher in summer to save energy',
            'Wash clothes in cold water to reduce water heating costs',
            'Use natural light during the day instead of artificial lighting',
            'Install programmable thermostats to optimize heating and cooling',
            'Seal air leaks around windows and doors to improve insulation',
            'Use energy-efficient appliances with ENERGY STAR ratings',
            'Turn off lights when leaving a room',
            'Use ceiling fans to circulate air and reduce AC usage'
        ]
        
        for suggestion_text in suggestions_data:
            Suggestion.objects.get_or_create(
                tip=suggestion_text,
                defaults={
                    'approved': True,
                    'votes': random.randint(0, 50)
                }
            )

    def create_sample_goals(self, users):
        """Create sample energy goals"""
        for user in users:
            # Create monthly goal
            EnergyGoal.objects.get_or_create(
                user=user,
                goal_type='monthly',
                defaults={
                    'target_consumption': round(random.uniform(800, 1200), 1),
                    'start_date': timezone.now().replace(day=1),
                    'end_date': timezone.now().replace(day=1) + timedelta(days=30),
                    'is_active': True
                }
            )
            
            # Create weekly goal
            EnergyGoal.objects.get_or_create(
                user=user,
                goal_type='weekly',
                defaults={
                    'target_consumption': round(random.uniform(200, 300), 1),
                    'start_date': timezone.now() - timedelta(days=timezone.now().weekday()),
                    'end_date': timezone.now() - timedelta(days=timezone.now().weekday()) + timedelta(days=6),
                    'is_active': True
                }
            )
