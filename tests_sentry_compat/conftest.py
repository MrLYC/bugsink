"""
Test configuration - minimal Django setup for testing without database
"""

import os
import sys
import django
from django.conf import settings

# Configure Django settings
settings.configure(
    DEBUG=True,
    DATABASES={
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': ':memory:',
        }
    },
    INSTALLED_APPS=[
        'django.contrib.contenttypes',
        'django.contrib.auth',
    ],
    ROOT_URLCONF='tests.urls',
    USE_TZ=True,
    SECRET_KEY='test-secret-key',
)

# Setup Django
django.setup()
