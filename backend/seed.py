#!/usr/bin/env python
"""
Seed default users and camera records into the database.
Run: python seed.py
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from django.contrib.auth import get_user_model
from alerts.models import Camera

User = get_user_model()

# Create default admin
admin, created = User.objects.get_or_create(
    username='admin',
    defaults={
        'email': 'admin@autosecure.org',
        'role': 'Admin',
        'is_staff': True,
        'is_superuser': True,
    }
)
if created:
    admin.set_password('admin123')
    admin.save()
    print("✓ Created admin user")
else:
    print("✓ Admin user already exists")

# Create default security operator
guard, created = User.objects.get_or_create(
    username='guard_01',
    defaults={
        'email': 'guard@autosecure.org',
        'role': 'Security Personnel',
    }
)
if created:
    guard.set_password('guard123')
    guard.save()
    print("✓ Created guard_01 user")
else:
    print("✓ guard_01 user already exists")

# Register Camera 1
camera, created = Camera.objects.get_or_create(
    id=1,
    defaults={
        'name': 'Main Lab Server Pod & Assets',
        'stream_source': '../datasets/laboratory_test.mp4',
        'is_active': True,
    }
)
if created:
    print("✓ Created Camera 1")
else:
    print("✓ Camera 1 already exists")

print("\nDatabase seeding complete!")
