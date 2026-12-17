# Medical School

Платформа для учебных клинических задач и обсуждений. Frontend: Vue 3 + Vite. Backend: FastAPI, SQLAlchemy async, MySQL 8.

## Запуск полного приложения через Docker

Нужны Docker Engine и Docker Compose v2.

```sh
cp .env.example .env
docker compose up --build -d
```

В Windows скопируйте `.env.example` в `.env` вручную. Перед развёртыванием замените локальные значения `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD` и `SESSION_SECRET` на уникальные секреты. Для `APP_ENV=production` ключ с префиксом `local-only-change-` намеренно отклоняется; приложение ожидает HTTPS за reverse proxy, чтобы безопасно установить session cookie.

После запуска откройте `http://localhost:8000`. Первый администратор `admin` включён в начальные данные, но пароль в SQL-дампе отключён. Установите его интерактивно:

```sh
docker compose exec backend python -m backend.app.cli set-password admin
```

Пять демонстрационных пользователей (`anna`, `boris`, `vera`, `dmitry`, `elena`) также имеют отключённые пароли. Задайте каждому отдельный пароль той же командой. Для локальной демонстрации можно задать `DEMO_USER_PASSWORD` в `.env`: он установит общий временный пароль только тем seeded-пользователям, у которых пароль ещё отключён. Не используйте общий пароль на публичном сайте.

Начальный SQL-дамп `database/medic-school.sql` загружается MySQL автоматически только при создании пустого volume. Он содержит 1 администратора, 5 пользователей, 10 задач, 3 темы, 6 комментариев и разное количество решённых задач для каждого пользователя. Обычный `docker compose down` сохраняет данные. Не удаляйте volume с данными, если не хотите потерять базу.

## Развёртывание на Amvera

Для полного сайта выберите в настройках сборки Amvera Docker/Dockerfile, укажите корневой `Dockerfile` и внутренний порт `80`. [Dockerfile](./Dockerfile) собирает Vue-интерфейс и Python API в один образ; Uvicorn слушает `0.0.0.0:80`. `amvera.yml` относится к отдельному Python-сценарию сборки и для Docker-сборки не нужен.

В настройках приложения задайте `APP_ENV=production` и `SESSION_SECRET` — уникальную случайную строку длиной от 32 символов. По умолчанию контейнер сохраняет SQLite-базу в `/data/medic-school.db`; подключите постоянное хранилище Amvera к `/data`, иначе данные могут пропасть при пересоздании контейнера. Если используете MySQL, задайте `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DATABASE`, `MYSQL_USER` и `MYSQL_PASSWORD` вместо SQLite; база данных — отдельный сервис, она не запускается внутри Dockerfile. Для начальных данных импортируйте `database/medic-school.sql` в эту MySQL-базу.

Для новой пустой базы создайте первого администратора в консоли запущенного Docker-контейнера:

```sh
python -m backend.app.cli create-admin admin "Администратор"
```

Введите и подтвердите пароль длиной не менее 12 символов. Если база загружена из `database/medic-school.sql` и в ней уже есть учётная запись `admin`, задайте ей пароль командой `python -m backend.app.cli set-password admin`.

## Возможности

- Регистрация и вход с безопасными подписанными сессиями; защита изменяющих запросов CSRF-токеном.
- Профиль: редактирование имени и информации «о себе», загрузка и хранение изображения в MySQL BLOB, экспорт статистики ответов в PDF.
- Задачи: просмотр, выбор ответа и пояснение; проверка и сохранение результата на сервере.
- Форум: создание тем и комментариев.
- Панель администратора: создание/изменение/удаление задач, создание администраторов, удаление аккаунтов, тем и комментариев. Нельзя удалить собственную или последнюю учётную запись администратора.
- Swagger API: `/api/docs`; проверка готовности: `/api/health`.

## Локальная разработка

Frontend:

```sh
npm ci
npm run dev
```

Во время разработки запросы `/api` проксируются на backend `http://127.0.0.1:8000`. Для локального Python-окружения:

```sh
python -m venv .venv
.venv/Scripts/activate
pip install -r requirements.txt
uvicorn backend.app.main:app --reload
```

По умолчанию backend использует SQLite для локальных проверок; Docker Compose подключает MySQL. Создание таблиц выполняется при старте. В production для эволюции схемы следует выпускать версионированные миграции и проверять их до обновления сервиса.

Запуск API-тестов:

```sh
pip install -r requirements-dev.txt
pytest
```

## Хостинг

Полный backend и MySQL нельзя запустить на GitHub Pages. Workflow `.github/workflows/deploy.yml` публикует только frontend; для полного приложения используйте Dockerfile/Compose на VPS или Docker-хостинге и настройте HTTPS reverse proxy. Frontend, собранный в Docker-образ, обслуживается тем же FastAPI origin, поэтому авторизация и API работают без междоменных cookie.

При публикации только frontend на GitHub Pages аккаунты, база и защищённые API-функции недоступны.
