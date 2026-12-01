# Автори та книжки

Невеликий Django-застосунок для перегляду й керування авторами та книжками.

```powershell
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Список книжок розбитий на сторінки. Створення, редагування та видалення доступні
лише після входу (`/accounts/login/`) і лише для власних записів.
