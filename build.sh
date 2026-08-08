#!/bin/bash
set -e
echo "Building project for Vercel..."
pip install -r requirements.txt
echo "Running collectstatic..."
python manage.py collectstatic --noinput
echo "Applying migrations..."
python manage.py migrate
