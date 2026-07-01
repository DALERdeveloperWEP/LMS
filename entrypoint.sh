#!/bin/sh

# Wait for database
echo "Waiting for postgres..."
while ! nc -z $DB_HOST $DB_PORT; do
  sleep 0.1
done
echo "PostgreSQL started"

# Apply database migrations
echo "Applying database migrations..."
python manage.py migrate

# Create superuser if it doesn't exist
echo "Creating default superuser..."
python manage.py shell <<EOF
from django.contrib.auth import get_user_model
User = get_user_model()
email = 'admin@center.uz'
if not User.objects.filter(email=email).exists():
    try:
        # Try custom User model with email as primary identifier
        User.objects.create_superuser(email=email, password='changeme')
        print("Superuser created with email.")
    except Exception as e:
        # Fallback to standard User model
        try:
            User.objects.create_superuser(username='admin', email=email, password='changeme')
            print("Superuser created with username and email.")
        except Exception as ex:
            print("Failed to create superuser:", ex)
else:
    print("Superuser already exists.")
EOF

# Execute the CMD passed to Docker
exec "$@"
