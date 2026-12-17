# Лабораторная №3 · Docker и Kubernetes

TaskFlow использует исходники из соседней папки [lab_2](../lab_2). Сохраняйте обе папки рядом. В lab_3 находятся отдельные сборки образов, Docker Compose, манифесты Kubernetes и сценарии демонстрации. В корне репозитория есть [проверка для GitHub Actions](../.github/workflows/lab3.yml).

## 1. Подготовка

Понадобятся Python 3.11+, Docker с Compose v2 и Linux-контейнерами, kubectl и Minikube с драйвером Docker. Выделите Docker не менее 2 CPU, желательно 6 ГБ памяти и 15 ГБ свободного места. Команды ниже подходят для PowerShell и Bash. В Linux при необходимости замените python на python3.

Из корня репозитория выполните

~~~sh
cd lab_3
python init.py
docker compose up --build -d --wait --wait-timeout 180
docker compose ps
python smoke.py
~~~

Откройте [TaskFlow](http://127.0.0.1:8080) или [Swagger](http://127.0.0.1:8080/docs). При занятом порте укажите в PowerShell `$env:LAB3_PORT=8081` перед запуском и вызовите `python smoke.py http://127.0.0.1:8081`. Порты остальных контейнеров доступны внутри сети Compose. Для перехода в Minikube остановите Compose, сохранив тома и образы.

~~~sh
docker compose down
~~~

Скрипт init.py однократно создаёт локальный .env со случайными ключами JWT и внутренних запросов и паролем RabbitMQ. Файл игнорируется Git. Не удаляйте его при существующих томах брокера. Данные Compose и Kubernetes независимы.

## 2. Кластер и запуск

~~~sh
minikube start -p taskflow --driver=docker --cpus=2 --memory=3900 --kubernetes-version=v1.32.0
python deploy.py
python demo.py --recover
~~~

deploy.py получает список образов из Compose, проверяет их наличие и переносит в профиль taskflow. Затем он применяет `kubectl --context taskflow apply -k .` и ждёт готовности. При изменении исходников повторите `docker compose build` и `python deploy.py`. Для обновления локальных тегов скрипт перезапускает Deployment приложений. Если вы очистили образы, загрузите также `docker compose pull rabbitmq`.

Kustomize встроен в kubectl. Запускайте его из lab_3, где лежит kustomization.yaml. Он создаёт Secret из .env и подставляет имя с хешем в secretKeyRef. Прямое применение папки k8s пропустит Secret. Не публикуйте вывод kubectl kustomize с реальными ключами. Base64 не защищает секреты от чтения.

Для работы с интерфейсом оставьте открытым отдельный терминал

~~~sh
kubectl --context taskflow -n taskflow port-forward service/gateway 8080:8000
~~~

В браузере используйте те же адреса, что для Compose. Отдельной командой в другом терминале можно повторить `python smoke.py`. Для остановки перенаправления нажмите Ctrl+C. Если Pod, к которому подключилось перенаправление, удалён, запустите команду заново.

## 3. Что показать на защите

~~~sh
kubectl --context taskflow -n taskflow get pods -o wide
kubectl --context taskflow -n taskflow get services
kubectl --context taskflow -n taskflow get deployments
kubectl --context taskflow -n taskflow get pvc,configmaps,secrets
kubectl --context taskflow -n taskflow logs deployment/task --tail=20
kubectl --context taskflow -n taskflow logs deployment/notification --tail=20
~~~

В исходном состоянии ожидаются восемь готовых Pod, восемь Service, восемь Deployment и семь привязанных PVC. В логах Task и Notification сопоставьте TaskCreated confirmed и TaskCreated processed по идентификатору события.

Сценарий demo.py открывает временный порт 18080 и вызывает smoke.py. Каждый прогон создаёт отдельную учебную учётную запись и проверяет вход, профиль, создание проекта, задачи и комментария, переход в DONE и отметку уведомления прочитанным. При ошибке сценарий завершается с ненулевым кодом. С ключом --recover он увеличивает число реплик Gateway до трёх, удаляет один Pod, сверяет имена готовых Pod до и после, повторяет запросы и восстанавливает исходное число реплик.

Для ручной демонстрации сначала выполните

~~~sh
kubectl --context taskflow -n taskflow scale deployment/gateway --replicas=3
kubectl --context taskflow -n taskflow rollout status deployment/gateway
kubectl --context taskflow -n taskflow get pods -l app=gateway
~~~

В PowerShell удалите одну реплику и наблюдайте за её заменой

~~~powershell
$pod = kubectl --context taskflow -n taskflow get pods -l app=gateway -o jsonpath='{.items[0].metadata.name}'
kubectl --context taskflow -n taskflow delete pod $pod
kubectl --context taskflow -n taskflow get pods -l app=gateway -w
~~~

Когда снова будут готовы три Pod, нажмите Ctrl+C и верните исходный масштаб

~~~sh
kubectl --context taskflow -n taskflow scale deployment/gateway --replicas=1
~~~

Service направляет новые соединения на готовые реплики. Port-forward закрепляется за одним Pod, поэтому через него нельзя доказать балансировку запросов. При удалении Pod контроллер ReplicaSet восстанавливает желаемое число реплик.

## 4. Решения по архитектуре

| Компонент | Порт | Данные |
|---|---:|---|
| gateway | 8000 | Без локального состояния, раздаёт интерфейс и проверяет JWT |
| auth | 8001 | SQLite, учётные записи |
| user | 8002 | SQLite, профили |
| project | 8003 | SQLite, проекты |
| task | 8004 | SQLite, задачи и outbox |
| comment | 8005 | SQLite, комментарии |
| notification | 8006 | SQLite, уведомления |
| rabbitmq | 5672, 15672 | Очередь, постоянное имя узла и отдельный том |

- Семь Dockerfile используют python:3.12-slim. Контекст сборки — lab_2 с его .dockerignore. Слой установки зависимостей зависит от requirements.txt. В образ копируются common и только один сервис. UID/GID 10001, команда запуска в формате exec, в Kubernetes корневая файловая система приложений доступна только для чтения.
- В k8s каждый файл приложения объединяет Service, Deployment и при необходимости PVC. ConfigMap содержит адреса вида http://project:8003 и параметры приложения. Для доступа внутри namespace используются DNS-имена ClusterIP. Secret передаётся каждому контейнеру только по необходимым ключам.
- Каждой базе SQLite выделен собственный PVC ReadWriteOnce. Для сервисов с данными используется одна реплика и Recreate, чтобы обновление не запускало двух писателей. Масштабируется Gateway. Для RabbitMQ сохраняется hostname, от которого зависит имя каталога данных.
- Для приложений livenessProbe проверяет /health, readinessProbe — /ready. У Task отключена только проверка HTTP-зависимостей в readiness, поскольку Project и Comment сами проверяют Task. База и RabbitMQ остаются обязательными, при работе с задачами по-прежнему проверяются права через Project. Gateway проверяет готовность всех сервисов. RabbitMQ использует rabbitmq-diagnostics.
- В манифестах заданы requests и limits. Auth получил больше памяти для scrypt, брокер — для виртуальной машины Erlang. Для диагностики используйте kubectl describe pod, kubectl get events и kubectl logs с параметрами --context taskflow -n taskflow.

## 5. Остановка

~~~sh
minikube stop -p taskflow
minikube start -p taskflow
~~~

Полное удаление учебного кластера вместе с его данными выполняет `minikube delete -p taskflow`. Оно не затрагивает тома Docker Compose.

## Проверка реализации

В рабочем окружении прошли проверка Compose, docker compose build --check для семи Dockerfile, проверка синтаксиса workflow и проверка 26 ресурсов через kubectl kustomize и kubeconform для Kubernetes 1.32.0. Проверен импорт семи приложений с изолированными исходниками. Семь тестов и smoke.py прошли на работающем стенде лабораторной №2.

Локально доступно около 700 МБ на диске Docker с драйвером vfs. Для Minikube выполнен только start --dry-run. Фактическую сборку новых образов, масштабирование и восстановление Pod проверяет отдельный workflow TaskFlow Minikube после отправки изменений на GitHub. Результат проверки смотрите в журнале задания minikube.

## Установка на Windows и перенос в копию проекта

Если Docker Desktop уже запускает лабораторную №2, оставьте его в режиме Linux containers. Включать встроенный Kubernetes в Docker Desktop не нужно. Minikube создаст отдельный кластер с профилем taskflow. В PowerShell можно установить недостающие программы через Windows Package Manager

~~~powershell
winget install -e --id Python.Python.3.12
winget install -e --id Kubernetes.kubectl
winget install -e --id Kubernetes.minikube
~~~

Откройте новый терминал. Выполните python --version, docker info, docker compose version, kubectl version --client и minikube version. Если команда python недоступна, используйте py -3.12. Установка Python-библиотек на Windows не нужна.

При ручном переносе добавьте lab_3 и обновите lab_2/common/runtime.py, lab_2/common/settings.py и lab_2/tests/test_flow.py. Сохраните локальный lab_2/.env. Файл .github/workflows/lab3.yml нужен только для GitHub Actions. Для полностью локального запуска его можно не переносить. При push в копию репозитория другие активные workflow тоже могут сработать.

Если PowerShell сообщает о недоступности Docker Engine, запустите Docker Desktop и дождитесь запуска движка. Если порт 8080 занят, перенаправьте другой локальный порт командой kubectl --context taskflow -n taskflow port-forward service/gateway 8090:8000 и откройте http://127.0.0.1:8090. Для demo.py оставьте свободным порт 18080.
