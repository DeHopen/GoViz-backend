# Bildigo Visualization Service — Backend

Backend-сервис визуализации Go-файлов с помощью инструмента **bildigo**.

## Стек

- **Python 3.11+**
- **FastAPI** — асинхронный веб-фреймворк
- **Uvicorn** — ASGI-сервер
- **bildigo** — инструмент визуализации Go-кода (бинарник входит в состав проекта)

## Структура проекта

```
Back/
├── app/
│   ├── main.py              # Точка входа FastAPI-приложения
│   ├── config.py             # Конфигурация (пути, лимиты)
│   ├── api/
│   │   └── projects.py       # REST API эндпоинты
│   ├── services/
│   │   └── bildigo.py        # Асинхронный запуск bildigo
│   ├── models/
│   │   └── project.py        # Pydantic-модели данных
│   └── storage/
│       └── manager.py        # Хранение файлов и метаданных
├── bildigo/
│   └── bildigo               # Скомпилированный бинарник (входит в репозиторий)
├── uploads/                   # Хранилище загрузок (создаётся автоматически)
├── requirements.txt
├── .gitignore
└── README.md
```

## Установка и запуск

### 1. Настройка окружения

```bash
cd Back
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Запуск сервера

Бинарник `bildigo` уже включён в проект, дополнительная сборка не требуется.

```bash
source .venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Сервер будет доступен по адресу: `http://localhost:8000`

Swagger-документация: `http://localhost:8000/docs`

## API

### Эндпоинты

| Метод    | URL                        | Описание                     |
|----------|----------------------------|------------------------------|
| `POST`   | `/api/files`               | Загрузка `.go` файла         |
| `GET`    | `/api/files`               | Список загруженных файлов    |
| `GET`    | `/api/files/{id}`          | Метаданные файла             |
| `GET`    | `/api/files/{id}/view`     | HTML-визуализация             |
| `DELETE` | `/api/files/{id}`          | Удалить файл                 |
| `GET`    | `/health`                  | Проверка работоспособности   |

### Загрузка файла

**POST** `/api/files`

Параметры формы (`multipart/form-data`):

| Параметр | Тип  | Обязательный | Описание            |
|----------|------|:------------:|---------------------|
| `file`   | file | ✅           | Одиночный `.go` файл |

**Пример:**

```bash
curl -X POST http://localhost:8000/api/files -F "file=@main.go"
```

### Просмотр результата

```bash
# Метаданные файла
curl http://localhost:8000/api/files/{id}

# HTML-визуализация (открыть в браузере)
open "http://localhost:8000/api/files/{id}/view"
```

## Конфигурация

Настройки задаются через переменные окружения:

| Переменная        | По умолчанию          | Описание                    |
|-------------------|-----------------------|-----------------------------|
| `BILDIGO_BIN`     | `./bildigo/bildigo`   | Путь к бинарнику bildigo    |
| `BILDIGO_TIMEOUT` | `120`                 | Таймаут обработки (секунды) |

## Ограничения

- Максимальный размер файла: **10 МБ**
- Допустимый формат: только `.go`
- Таймаут обработки: **120 секунд**
