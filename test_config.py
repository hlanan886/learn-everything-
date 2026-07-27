import sys
sys.path.insert(0, '.')
from backend.config import settings
print('Settings loaded successfully!')
print(f'DATABASE_URL: {settings.DATABASE_URL}')
print(f'FRONTEND_URL: {settings.FRONTEND_URL}')