# Автори та книжки

Невеликий Django-проєкт із бібліотекою авторів і книжок та окремим застосунком блогу.

```powershell
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Список книжок розбитий на сторінки. Створення, редагування та видалення доступні
лише після входу (`/accounts/login/`) і лише для власних записів.

BlogApp доступний за адресою `/blog/posts/`: він підтримує створення дописів,
пагінацію, slug-посилання та редагування/видалення лише власником допису.
