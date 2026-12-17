# TaskFlow · Лабораторная работа №2

Веб-приложение для личных проектов, задач, комментариев и уведомлений. Интерфейс в gateway/web работает через API Gateway на одном порту с API. Node.js для запуска не требуется.

## Запуск

Нужны Docker с BuildKit и Compose v2. Из корня репозитория выполните

~~~sh
cd lab_2
docker compose up --build -d
docker compose ps
~~~

Дождитесь статуса healthy у восьми контейнеров. Откройте **[TaskFlow](http://localhost:8000/)**. Для проверки API есть [Swagger UI](http://localhost:8000/docs). Доступны также [OpenAPI](http://localhost:8000/openapi.json), [готовность](http://localhost:8000/ready) и [RabbitMQ Management](http://localhost:15672) (учебные логин и пароль — оба taskflow). Порты публикуются на loopback, AMQP слушает 5672.

Настройки по умолчанию подходят только для локальной демонстрации. Секреты Compose публичны. Перед использованием с реальными данными скопируйте .env.example в .env, задайте независимые случайные JWT_SECRET и INTERNAL_SECRET, смените учётные данные RabbitMQ до первой инициализации тома. JWT_SECRET должен содержать минимум 32 символа. JWT_MINUTES задаёт срок действия в минутах, HTTP_TIMEOUT — тайм-аут HTTPX в секундах. При занятом порте Auth задайте AUTH_HOST_PORT=18001 в .env. Внутри сети адрес останется auth:8001.

~~~sh
docker compose logs -f task notification
docker compose restart
docker compose down
~~~

Команда down сохраняет именованные тома. Ключ -v удалит данные.

## Работа в браузере

1. Откройте http://localhost:8000/ и нажмите «Зарегистрироваться». Если уже создавали аккаунт через Swagger, войдите с теми же данными. Токен сохраняется в пределах вкладки. Когда срок действия истечёт, войдите заново.
2. Нажмите «Создать проект», укажите название и добавьте задачи. Для нового проекта используйте плюс рядом с «Мои проекты».
3. Перетаскивайте карточки между колонками или нажмите на карточку и выберите статус. В этом же окне меняются приоритет и описание. Комментарии сохраняются отдельно по кнопке «Отправить».
4. Откройте «Уведомления», чтобы отметить сообщение прочитанным. Нажмите на своё имя для редактирования профиля.
5. Для удаления проекта сначала удалите комментарии, затем задачи и сам проект.

Если у вас уже запущена предыдущая версия, обновите файлы проекта и выполните из lab_2 команду `docker compose up -d --build --no-deps gateway`. Базы данных сохранятся.

## Архитектура

Python 3.12 и FastAPI дают типизированные HTTP-обработчики и OpenAPI. Pydantic проверяет входные данные и настройки. SQLAlchemy работает с локальными SQLite-файлами без отдельного сервера БД. HTTPX используется там, где нужен немедленный результат проверки доступа. RabbitMQ позволяет доставить уведомление позже, даже если брокер был недоступен при записи задачи.

| Сервис и Swagger | Ответственность | Том |
|---|---|---|
| [Gateway](http://localhost:8000/docs) | JWT, маршрутизация, сборка OpenAPI | — |
| [Auth](http://localhost:8001/docs) | Уникальный email, scrypt с индивидуальной солью, JWT | auth_data |
| [User](http://localhost:8002/docs) | Имя, email и дата регистрации | user_data |
| [Project](http://localhost:8003/docs) | Проекты и проверка владельца | project_data |
| [Task](http://localhost:8004/docs) | Задачи и transactional outbox | task_data |
| [Comment](http://localhost:8005/docs) | Комментарии и проверка автора | comment_data |
| [Notification](http://localhost:8006/docs) | Получатель, текст, отметка прочтения | notification_data |

Каждый сервис создаёт таблицы при запуске в своём /data/store.db. Внешние сущности представлены UUID. Брокер использует том broker. Общий код в common содержит настройки, HTTP-клиент, обработку ошибок, подключение к БД и RabbitMQ. В каждой папке сервиса есть собственные конфигурация, модели, схемы, логика, API и точка запуска. Dockerfile используют общие слои исходников, каждый контейнер запускает один процесс приложения.

~~~mermaid
flowchart LR
  Client[Swagger / HTTP] --> G[API Gateway]
  G --> A[Auth]
  G --> U[User]
  G --> P[Project]
  G --> T[Task]
  G --> C[Comment]
  G --> N[Notification]
  A -->|создать профиль| U
  C -->|доступ| T
  T -->|доступ| P
  P -->|проверка перед удалением| T
  T -->|проверка перед удалением| C
  T -->|TaskCreated| B[(RabbitMQ)]
  B --> N
~~~

Gateway и сервисы проверяют подпись и срок действия JWT. Идентификатор берётся из sub. Внутренние операции создания профиля и проверки зависимых записей требуют X-Internal-Secret и недоступны через Gateway. При обрыве регистрации можно повторить запрос с тем же паролем. До подтверждения профиля вход заблокирован.

~~~mermaid
sequenceDiagram
  participant U as Клиент
  participant G as Gateway
  participant T as Task
  participant P as Project
  participant B as RabbitMQ
  participant N as Notification
  U->>G: POST /api/tasks + JWT
  G->>T: JWT, X-Request-ID
  T->>P: GET /api/projects/{id}
  P-->>T: 200, владелец проверен
  T->>T: COMMIT задачи и события
  T-->>G: 201
  G-->>U: Задача
  T->>B: TaskCreated из outbox
  B-->>T: Publisher confirm
  T->>T: Удалить запись outbox
  B->>N: Событие с event_id
  N->>N: INSERT ON CONFLICT DO NOTHING и COMMIT
  N-->>B: ACK
  U->>G: GET /api/notifications
  G->>N: JWT
  N-->>G: Список
  G-->>U: Уведомления
~~~

Событие содержит type, event_id, task_id, title, project_id и user_id. Очередь долговечная, сообщения persistent. При ошибке обработчик подключается повторно. Доставка допускает повторы, ключ уведомления равен event_id. При недоступности брокера /ready возвращает 503, при этом Task продолжает принимать задачи. В JSON-логах поле request_id связывает HTTP-запрос с публикацией и получением события. GET /health проверяет сам процесс.

## Публичные операции и демонстрация

Все пути в таблице имеют префикс /api. В [docs/demo.http](docs/demo.http) приведена последовательность запросов с JSON и подстановкой идентификаторов для REST Client.

| Метод | Путь | Операция |
|---|---|---|
| POST | /auth/register, /auth/login | Регистрация, вход |
| GET | /auth/verify | Проверка JWT |
| GET, PATCH | /users/me | Профиль, изменение имени |
| POST, GET | /projects | Создание, список |
| GET, PATCH, DELETE | /projects/{id} | Работа с проектом |
| POST, GET | /tasks | Создание, список с параметром project_id |
| GET, PATCH, DELETE | /tasks/{id} | Работа с задачей |
| POST, GET | /comments | Создание, список с параметром task_id |
| PATCH, DELETE | /comments/{id} | Изменение, удаление |
| GET | /notifications | Свои уведомления |
| PATCH | /notifications/{id}/read | Отметка прочтения |

В Swagger нажимайте **Try it out**, затем **Execute**.

1. В register отправьте {"name":"Анна","email":"anna@example.org","password":"MyStudyPass42"}. В login передайте только email и password. Пароль должен содержать 8–256 символов.
2. Скопируйте access_token в **Authorize** без префикса Bearer. Выполните GET /api/users/me.
3. Создайте проект с телом {"title":"Учёба"}. Скопируйте id ответа.
4. Создайте задачу с телом {"project_id":"UUID проекта","title":"Сдать работу","priority":"HIGH"}, подставив полученный UUID. Сохраните id задачи. Допустимы LOW, MEDIUM и HIGH.
5. Откройте список уведомлений. При необходимости повторите GET через секунду. Найдите запись с нужным task_id и сохраните её id.
6. Добавьте комментарий {"task_id":"UUID задачи","text":"Готово"}. Через PATCH задачи отправьте {"status":"DONE"}. Возможные статусы — TODO, IN_PROGRESS, DONE.
7. Вызовите PATCH /api/notifications/{id}/read с id уведомления. Проверьте is_read=true.
8. Для удаления сначала удалите комментарии, затем задачу и проект. Обратный порядок даст 409.

Ошибки содержат detail. Коды 400 и 422 означают некорректную операцию или данные, 401 и 403 — проблему аутентификации или прав, 404 — отсутствие ресурса, 409 — конфликт. При внутренней ошибке возвращается 500, при недоступности зависимости — 503, при тайм-ауте — 504.

## Тесты и независимый запуск

Из lab_2 с запущенным Compose и Python 3.11+ выполните

~~~sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt pytest
python -m pytest -q
~~~

В Windows PowerShell для активации используйте .\.venv\Scripts\Activate.ps1. Тесты создают уникальные учебные аккаунты. Сквозной тест работает через Gateway без заглушек. Отдельный тест отправляет два одинаковых события и контрольное сообщение через настоящий RabbitMQ. Подмена HTTPX используется только в модульных проверках ошибок.

Чтобы запустить отдельный процесс вне Docker, создайте .env из примера и согласуйте секреты с остальными сервисами. Выполните, например, python -m services.task-service.main из lab_2. По тому же принципу запускаются другие каталоги сервисов и python -m gateway.main. Освободите соответствующий порт. Настройки PORT, DB_PATH, SERVICE, AUTH_URL, USER_URL, PROJECT_URL, TASK_URL, COMMENT_URL, NOTIFICATION_URL, RABBIT_HOST и RABBIT_PORT читаются через Pydantic Settings. Локальные адреса по умолчанию используют localhost.

## Фактическая проверка

- docker compose config -q и docker compose up --build -d выполнены. Запущены восемь контейнеров. В проверочном окружении порт 8001 был занят, поэтому Auth опубликован на 18001. Из-за отсутствия доступа к PyPI из сборщика пакеты предварительно скачаны командой python -m pip download --only-binary=:all: -r requirements.txt -d wheels. Этот необязательный каталог исключён из Git.
- Pytest прошёл 7 из 7 тестов, включая загрузку HTML, CSS и JavaScript. Проверены регистрация, JWT, профиль, CRUD, валидация, чужие объекты, конфликты удаления, события и уведомления, тайм-аут и недоступность HTTP-сервиса.
- По HTTP проверены /health, /ready, /docs и /openapi.json всех приложений. В общей схеме проверены 21 операция, ссылки на схемы и Bearer. Демонстрация выполнена HTTP-запросами. Визуальное отображение Swagger в браузере не проверялось.
- При остановке User шлюз вернул 503. При остановке RabbitMQ задача сохранилась, а после его запуска пришло ровно одно уведомление. После docker compose restart подтверждены повторный вход и сохранность профиля, проекта, задачи, комментария и уведомления.

## CI/CD через GitHub Actions

GitHub загружает файлы из [.github/workflows](../.github/workflows) в корне репозитория. Команды приложения выполняются из lab_2.

- [ci.yml](../.github/workflows/ci.yml) запускается на push и pull request. На временном Ubuntu runner устанавливаются Python 3.12 и зависимости, выполняются unit-тесты и проверяются обе конфигурации Compose. Затем CI собирает семь образов, запускает их с RabbitMQ, ждёт готовности, вызывает /health и /ready у каждого приложения и выполняет tests/test_flow.py. После проверки временные контейнеры и тестовые тома удаляются.
- Только после успешной проверки push в main CI вызывает [cd.yml](../.github/workflows/cd.yml) через workflow_call. Проверенные образы передаются из того же запуска в архиве taskflow.tar со сроком хранения один день. Повторная сборка при публикации не нужна. При истечении срока хранения перезапустите весь CI.
- CD сверяет коммит с текущей вершиной main. Для каждого компонента публикуются теги с полным SHA и latest. Например, образ шлюза — ghcr.io/westbalance/pad1_1-gateway:latest. Префикс вычисляется из владельца и имени репозитория в нижнем регистре. Для остальных компонентов используются суффиксы auth, user, project, task, comment и notification.
- Выделенный runner на сервере применяет [docker-compose.deploy.yml](docker-compose.deploy.yml) поверх основной конфигурации. Этот файл отключает build и задаёт образы по SHA. RabbitMQ использует официальный образ. Compose сохраняет именованные тома, ждёт готовности до 180 секунд, затем [check-health.sh](check-health.sh) проверяет 14 HTTP-адресов. Ошибка завершает задание с отказом. Автоматического отката нет.

### Настройка репозитория и сервера

1. В Settings → Actions → General разрешите GitHub Actions и официальные actions/checkout, setup-python, upload-artifact и download-artifact. Политика организации должна разрешать запись packages: write при публикации. Для GHCR используется автоматически выдаваемый GITHUB_TOKEN. У задания deploy есть только чтение содержимого и пакетов. Если пакеты уже существуют, предоставьте репозиторию доступ к ним в Package settings → Manage Actions access.
2. Защитите main от непроверенных изменений. Создайте Settings → Environments → production, разрешите развёртывание только из main. Для полностью автоматического запуска оставьте ручное согласование выключенным.
3. В разделе Environment secrets окружения production задайте четыре значения из таблицы. Секреты доступны только этапу развёртывания. Не добавляйте .env в Git.

| GitHub Secret | Значение |
|---|---|
| JWT_SECRET | Случайный ключ подписи, минимум 32 символа |
| INTERNAL_SECRET | Другой случайный ключ межсервисного доступа, минимум 32 символа |
| RABBITMQ_DEFAULT_USER | Отдельный пользователь RabbitMQ |
| RABBITMQ_DEFAULT_PASS | Сильный пароль этого пользователя |

Для каждого ключа отдельно выполните `python -c "import secrets; print(secrets.token_hex(32))"`. Для существующего тома брокера укажите действующие данные. Изменение переменных начальной инициализации само по себе не меняет пароль в RabbitMQ.

4. На выделенном сервере Linux x86-64 установите Docker Engine с Compose v2.24.4 или новее, Git, Bash и curl. Пользователь runner должен выполнять docker info и docker compose version без sudo. Требуется исходящий HTTPS к GitHub, GHCR и Docker Hub. Освободите локальные порты 8000–8006, 5672, 15672. Приложение слушает loopback, поэтому проверяйте его на самом сервере или через SSH-туннель.
5. В Settings → Actions → Runners → New self-hosted runner выберите Linux x64. Выполните на сервере выданные GitHub команды загрузки и регистрации в отдельном каталоге. При регистрации добавьте метку taskflow и сохраните стандартные self-hosted, linux, x64. Запустите runner как службу из его каталога.

~~~sh
sudo ./svc.sh install
sudo ./svc.sh start
sudo ./svc.sh status
~~~

Используйте runner только для доверенных развёртываний. Доступ к Docker даёт широкие права на хосте. Для публичного репозитория ограничьте группу runner доверенным workflow, если это поддерживает ваша организация. Одна метка не изолирует runner от чужих заданий. Не подключайте сервер с секретами к недоверенным workflow.

6. Проверьте статус Idle в GitHub. После push в main откройте Actions → TaskFlow CI и проверьте задания test, delivery / publish и delivery / deploy. Без доступного runner с нужными метками deploy останется в очереди. После доставки на сервере выполните `curl -fsS http://127.0.0.1:8000/ready`.

### Ручное повторное развёртывание или откат

Из lab_2 на сервере используйте файлы нужной ревизии и те же четыре секрета в окружении. Для закрытых пакетов предварительно войдите в GHCR через docker login ghcr.io с правом read:packages. Введите токен по запросу. Команды ниже используют полный SHA текущей локальной ревизии, для которой образы уже опубликованы.

~~~sh
export IMAGE_PREFIX=ghcr.io/westbalance/pad1_1
export IMAGE_TAG=$(git rev-parse HEAD)
export COMPOSE_FILE=docker-compose.yml:docker-compose.deploy.yml
docker compose config -q
docker compose pull
docker compose up --no-build -d --wait --wait-timeout 180
bash check-health.sh
unset COMPOSE_FILE
~~~

Откат заменяет код, сохраняя данные. Проверьте совместимость схемы БД с выбранной версией. Перед изменениями схемы сделайте резервную копию томов.

### Проверка CI/CD в рабочем окружении

Оба workflow прошли локальную проверку actionlint с зарегистрированной меткой taskflow и проверку синтаксиса Bash. Проверены итоговые образы Compose без build, сохранение и загрузка семи Docker-образов, запуск с --wait, 14 HTTP-проверок, 3 unit-теста и 4 интеграционных теста. Здесь для Auth использовался AUTH_HOST_PORT=18001. Запуска в GitHub Actions, публикации в GHCR и удалённого развёртывания в рамках этой проверки не было.
