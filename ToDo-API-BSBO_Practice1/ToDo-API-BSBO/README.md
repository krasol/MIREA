# ToDo API — FastAPI, часть 3

API управления задачами по матрице Эйзенхауэра. Автор: Фан Иван Андреевич, БСБО-12-23.

## Запуск (Windows)

1. Остановите предыдущий сервер на порту 8000.
2. Запустите `setup.bat`, затем `start.bat`. Или выполните в CMD:

```cmd
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
venv\Scripts\python.exe -m uvicorn main:app --reload
```

Swagger: http://127.0.0.1:8000/docs. ReDoc: http://127.0.0.1:8000/redoc.

## Структура

- `main.py` — приложение FastAPI, подключение двух роутеров с префиксом `/api/v1`.
- `routers/tasks.py` — CRUD, фильтрация, поиск, вычисление квадранта.
- `routers/stats.py` — статистика.
- `database.py` — общий список `tasks_db`, четыре исходные задачи.
- `schemas.py` — Pydantic TaskBase, TaskCreate, TaskUpdate, TaskResponse.
- `test_cases.json`, `check_api.py` — сценарии и проверки реальных HTTP-запросов.
- `ToDo_Practice3.postman_collection.json` — коллекция с проверками статусов и JSON.

Хранилище находится в памяти: перезапуск сервера сбрасывает изменения. СУБД, Docker и ключи не нужны. `models.py` оставлен из исходного проекта как заготовка.

## Маршруты

| Метод | URL | Назначение |
|---|---|---|
| GET | `/` | Сведения об API |
| GET | `/api/v1/tasks` | Все задачи |
| GET | `/api/v1/tasks/quadrant/Q1` | Квадрант Q1–Q4 |
| GET | `/api/v1/tasks/status/completed` | Выполненные или pending |
| GET | `/api/v1/tasks/search?q=проект` | Поиск |
| GET | `/api/v1/tasks/1` | Задача по ID |
| GET | `/api/v1/stats` | Статистика |
| POST | `/api/v1/tasks/` | Создание (201) |
| PUT | `/api/v1/tasks/5` | Обновление переданных полей |
| PATCH | `/api/v1/tasks/5/complete` | Завершение |
| DELETE | `/api/v1/tasks/5` | Удаление (204, без тела) |

ID 5 — пример для первой созданной задачи. В ответах используются реальные ID.

POST: `{"title":"Новая задача","is_important":true,"is_urgent":false}`. Квадрант Q2 вычисляется сервером. Название 3–100 символов, описание до 500 и необязательно, важность и срочность обязательны. Строки `"True"` и `"False"` преобразуются Pydantic; произвольная строка отклоняется. Лишние поля игнорируются. PUT обновляет только указанные поля через `exclude_unset=True`; явный null допустим для description, но не для обязательных полей. PATCH сохраняет дату завершения, повторный запрос не меняет её. При возврате в работу PUT очищает дату. Исходная выполненная задача не имеет известной даты завершения, поэтому `completed_at` равен null.

## Проверки и скриншоты

1. Запустите сервер с четырьмя исходными задачами, не запускайте параллельные тесты.
2. `check_api.bat` выполнит 58 HTTP-запросов, проверит коды и содержимое JSON, удалит созданные тестовые задачи. `reports/api_report.html` и `reports/api_results.json` содержат фактические результаты. Это не скриншоты Swagger/Postman.
3. Перезапустите сервер перед проверками в Postman. В локальном Postman нажмите Import и выберите `ToDo_Practice3.postman_collection.json`. В коллекции base_url = http://127.0.0.1:8000. Запустите Run collection с одной итерацией, в исходном порядке. Переменные id1–id4 заполняются ответами POST. Коллекция удаляет свои тестовые задачи в конце; не меняйте порядок.
4. Для скриншотов отдельных запросов можно отправлять их по порядку вручную (Send). Снимайте метод, URL, Body, статус и JSON-ответ. Для повторного ручного прогона перезапустите сервер. Для длинного JSON прокрутите ответ или сделайте несколько снимков. Для DELETE 204 пустой ответ нормален.
5. Альтернатива: Swagger /docs → Try it out → Execute. Для короткого поиска и неправильного типа ID предпочтителен Postman, так как Swagger может остановить запрос на клиенте. Для автоматизации можно запустить `swagger_screenshots.bat` (нужен Playwright/Chromium и доступ к CDN Swagger). Скрипт проверяет операции по порядку, сохраняет фактические скриншоты и отмечает случаи, где UI не отправляет запрос. Перед запуском перезапустите сервер.
6. Сделайте снимки VS Code для main.py, routers/tasks.py, routers/stats.py и database.py. Желательно также schemas.py.

## Git

Обновите существующий проект (не добавляйте venv, __pycache__, reports или секреты).

```cmd
git add .
git commit -m "FastAPI Practice 3 - CRUD, Pydantic validation and versioned routers"
git push origin main
```
