# EventHub: подготовка к финальной защите

Это пособие объясняет реализованный код и порядок демонстрации. Оно не заменяет
практику: перед защитой нужно самостоятельно запустить проект, выполнить запросы
и прочитать указанные функции. Помощь ИИ использовалась для реализации, отладки,
тестов и объяснений; не следует говорить, что весь код написан без помощи.

## 1. Что именно сдаётся

EventHub — серверное API для площадок, событий, бронирования мест и отзывов.
Это продолжение Midterm и Endterm. Blog API и домашние работы HW1–4 — отдельный
репозиторий; они не стали приложениями EventHub.

В финальном документе: 30 баллов за техническую часть,10 за презентацию. Это не
обещание отдельного 30-минутного живого кодирования. Защита на английском,
офлайн; на проект отводится 10 минут. Преподаватель вправе задавать дополнительные
вопросы по коду и теории. Презентацию нужно загрузить в MS Teams Final Exam
Assignment до начала экзамена. Общая длительность экзамена 180 минут не означает,
что одному проекту дадут 180 минут.

В инструкции указан состав 4–5 человек. Пользователь подтвердил, что работает
один. Разрешение на индивидуальную и позднюю защиту не подтверждено. Выдумывать
участников или вклад команды нельзя. Actarum и загрузка в Teams также не
считаются выполненными только потому, что код работает.

## 2. Куда нажимать в GitHub

Откройте https://github.com/LukaModric19KING/eventhub. Во вкладке **Code** виден
список файлов. Слева над списком находится кнопка выбора ветки: выберите
**final**, чтобы смотреть именно финальные доработки. **midterm** и **endterm**
сохраняют предыдущие этапы. Если main уже обновлён до финала, те же файлы будут
и там; ветка final остаётся однозначной ссылкой для защиты.

- `README.md` — установка, команды, API и бизнес-правила. GitHub показывает его
  текст прямо в браузере; скачивать Markdown-программу не требуется.
- `docs/final-requirements.md` — все 19 технических критериев и ссылки на реализацию.
- `docs/erd.svg` — схема семи моделей; изображение открывается на GitHub.
- `docs/final-script-en.md` — английская речь по слайдам.
- `docs/final-demo.md` — демонстрация и подготовка Postman.
- `docs/final-verification.md` — фактические проверки, ограничения и версия кода.
- `apps/` — реализация; `tests/` — настоящие автоматические тесты.
- Кнопка **Code → Download ZIP** скачивает исходники. Нужно распаковать архив.
  Python, зависимости, Redis и база данных в ZIP не входят.
- В истории **Commits** видны реальные изменения. Не заявляйте, что даты или
  автор технической учётной записи доказывают самостоятельную работу студента.

Для запуска удобно открыть распакованную папку через **Open Folder** в VS Code.
В меню **Terminal → New Terminal** вводятся команды установки из README. На
другом компьютере имена системных команд Python могут отличаться; проект
рассчитан на Python 3.12 и Django 5.2.

## 3. Как поднять проект и что должно открыться

В папке проекта создайте виртуальное окружение и установите зависимости.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements/dev.txt
cp settings/.env.example settings/.env
```

Откройте `settings/.env` в редакторе и задайте случайный `EVENTHUB_SECRET_KEY`.
Это локальный секрет; его нельзя добавлять в GitHub или показывать на проекторе.
Затем выполните:

```sh
python manage.py migrate
python manage.py seed
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8001
```

`migrate` создаёт таблицы по миграциям. `seed` заполняет все модели учебными
данными. `createsuperuser` попросит ваши локальные данные администратора.
`runserver` запускает сервер и занимает этот терминал; не закрывайте его.

В другом терминале нужен Redis:

```sh
redis-server --bind 127.0.0.1 --port 6391 --save '' --appendonly no
```

Ещё в двух терминалах активируйте `.venv` и запустите worker и beat:

```sh
celery -A settings worker --pool=solo --loglevel=info
celery -A settings beat --loglevel=info
```

Откройте `http://127.0.0.1:8001/api/events/v1/events`. JSON или страница DRF с
данными — ожидаемый результат. Отдельного пользовательского сайта с красивой
главной страницей здесь нет. Админка: `http://127.0.0.1:8001/admin/`, логин —
созданный вами superuser. Письма показываются в консоли worker, а не приходят
на настоящую почту. Остановка процессов — Ctrl+C в соответствующих терминалах.

Для Postman: **Import → Files → docs/eventhub.postman_collection.json**. В
**Variables** установите `base_url=http://127.0.0.1:8001`. Пароль учебных owner/
reader смотрится локально в константе `DEMO_PASSWORD` seed-команды; это только
для демонстрационной базы. Запрос `login` сохраняет токены из заголовков в
локальные переменные коллекции. Не экспортируйте заполненные токены и пароли.
Не запускайте всю коллекцию автоматически: запросы требуют разных ролей и
состояний. Используйте конкретный подготовленный запрос.

## 4. Какие файлы за что отвечают

`manage.py` — вход в Django-команды. `settings/base.py` содержит общие настройки,
`settings/conf.py` читает переменные окружения, `settings/env/local.py` — местный
режим, `prod.py` — настройки PostgreSQL для production. `settings/urls.py`
связывает адрес запроса с методом ViewSet. Боевой деплой отдельно не проверялся.

В каждом приложении похожие файлы:

- `models.py` — структура таблиц, связи, ограничения, подписи и порядок.
- `serializers.py` — какие JSON-поля можно записывать и какие возвращать.
- `permissions.py` — кому разрешён запрос и конкретный объект.
- `views.py` — методы HTTP и выбор видимых данных.
- `services.py` — транзакции и бизнес-правила изменения данных.
- `tasks.py` — фоновые задачи Celery.
- `admin.py` — настроенная административная панель.

Общие механизмы: `apps/views.py` — CollectionMixin и ResourceViewSet;
`apps/filters.py` — проверка GET-параметров; `apps/pagination.py` — страницы;
`apps/serializers.py` — локализованный вывод; `apps/security.py` — Redis-токены и
лимиты; `apps/i18n.py` — выбор языка; `apps/common.py` — общие ошибки,
валидация, поиск и постановка задач после commit.

## 5. Пять приложений и семь моделей

**auths / User.** Пользователь с уникальным email вместо username, именем,
хешем пароля, ролями, признаком подтверждения email и языком EN/RU/KZ.

**venues / Venue и VenueClosure.** Площадка с владельцем и вместимостью.
Закрытие задаёт интервал недоступности площадки и переведённую причину.

**events / Event и Topic.** Событие имеет организатора, площадку, вместимость,
время, состояние и переводы. Topic — новая тема: уникальный slug и три имени.
Один Event может иметь несколько Topic, и одна Topic — несколько Event. Django
создаёт промежуточную таблицу M2M автоматически; это не восьмая вручную
определённая бизнес-модель и не шестое Django-приложение.

**bookings / Booking.** Бронь связывает пользователя с событием, хранит число
мест, состояние и срок удержания. Частичное UNIQUE-ограничение запрещает вторую
активную бронь того же пользователя на то же событие.

**reviews / Review.** Отзыв связан с автором и событием; оценка 1–5, текст на
трёх языках. UNIQUE по автору/событию запрещает повторный отзыв.

ForeignKey — много объектов ссылаются на один. M2M — много объектов с обеих
сторон. PROTECT запрещает удаление важного объекта, на который уже ссылается
история. CASCADE удаляет зависимые строки: например, закрытия вместе с
площадкой, если другие правила позволяют удалить саму площадку.

## 6. Что добавлено именно к финалу

**Раздельные сериализаторы.** Откройте `apps/events/serializers.py`. EventWriteSerializer
принимает изменяемые поля и ID тем; EventReadSerializer возвращает данные,
вложенные темы, безопасные сведения о площадке/организаторе и вычисляемые поля.
Аналогичное разделение сделано для остальных моделей. Причина: клиент не должен
присваивать чужого владельца, роль staff или количество свободных мест.

**Фильтрация.** Откройте `apps/filters.py`, EventQuerySerializer. Он проверяет
типы и допустимые значения `topic`, `min_available`, дат и сортировки. Затем
`apps/views.py` применяет фильтры к уже разрешённым пользователю данным.
Неверный параметр или его повторение возвращает 400. `format=json` поддерживается.
Это не позволяет отфильтровать чужую скрытую бронь и тем самым раскрыть её.

**Пагинация.** Откройте `apps/pagination.py`. По умолчанию 20 объектов, клиент
может запросить 1–100. Ответ содержит count, next, previous, results, page_size,
total_pages. Это ограничивает размер ответа и делает переходы предсказуемыми.
Список пользователей теперь тоже постраничный и доступен только staff.

**Темы.** Откройте Topic и Event.topics в `apps/events/models.py`, миграцию 0003,
TopicPermission, TopicViewSet и save_topic. Читать можно публично, менять —
staff. Все три имени обязательны. Тема, связанная с событием, не удаляется:
ответ 409. Удалять связь можно только у редактируемого draft-события.

**Статистика в SQL.** Откройте `apps/events/queries.py`, функцию event_catalog.
`reserved_seats` суммирует подтверждённые и ещё действующие pending-брони.
`available_seats` — вместимость минус занятые места, минимум 0; для событий,
которые уже нельзя бронировать, возвращается 0. `reviews_count` считает отзывы,
`average_rating` считает среднее; если отзывов нет, среднее null, а не выдуманный 0.

**Оптимизация.** `select_related` получает FK-объекты через JOIN,
`prefetch_related` одним отдельным запросом загружает M2M-темы. Subquery считает
брони и отзывы независимо. Если просто соединить две темы и несколько отзывов,
строки могут размножиться и SUM(quantity) станет завышенным. OuterRef связывает
подзапрос с текущим событием; Coalesce заменяет отсутствие суммы/счётчика на 0.
Тест проверяет постоянные 3SQL-запроса для списка из 1 и 10 событий: count, данные,
темы. Это не доказательство одинаковой скорости при любой нагрузке.

## 7. Как предотвращается продажа лишнего места

Откройте `apps/bookings/services.py`, save_booking, затем lock_event в
`apps/events/services.py`. Сначала начинается transaction.atomic. Блокируется
строка площадки, потом события через select_for_update. Проверяются состояние,
закрытия, срок и остаток мест. После этого бронь сохраняется.

Если два потока хотят последнее место на PostgreSQL, второй ждёт блокировку.
После первого commit он заново считает места и получает 409, а не создаёт
лишнюю бронь. Одинаковый порядок venue → event уменьшает риск взаимных
блокировок. SQLite не поддерживает эквивалент этих row locks: поэтому реальный
конкурентный тест запускается на PostgreSQL и пропускается на SQLite.

При изменении тем тоже блокируются существующие Topic. Если тема исчезла до
сохранения, получается контролируемая ошибка. При попытке обновить уже
удалённую Topic возвращается 404 вместо необработанного исключения сервера.

## 8. Состояния и разрешения

Event: DRAFT можно редактировать; отдельный publish переводит в PUBLISHED.
Завершившийся опубликованный Event фоновая задача переводит в COMPLETED.
Из draft/published разрешена отмена в CANCELLED. Опубликованную историю нельзя
произвольно переписать. Отмена события отменяет активные брони в транзакции.

Booking: PENDING удерживает места 15 минут. CONFIRMED подтверждает бронь.
EXPIRED освобождает истёкшее удержание; CANCELLED — отменённая бронь. Даже
если beat остановлен, истёкшая pending-бронь не входит в расчёт занятых мест.
Нельзя отменить бронь завершившегося события, чтобы стереть основание отзыва.

Review разрешён подтверждённому участнику после завершения события. Автор
может менять/удалять свой отзыв, staff — модерировать. Пользователь не должен
видеть чужие личные брони. Видимость ограничивается queryset, после получения
объекта отдельно вызывается check_object_permissions.

TopicPermission допускает публичное чтение и только staff-запись. Venue меняет
владелец/staff; Event — организатор/staff с проверкой состояния; User изменяет
только безопасные поля собственного профиля. Роли и подтверждение email нельзя
назначить через PATCH профиля. В админке все модели настроены, но обычные
бизнес-формы только читаются: для изменений используется API и сервисы.

## 9. JWT, Redis и ошибки HTTP

JWT — подписанный токен доступа. Login возвращает профиль в JSON, access и
refresh — в X-Access-Token/X-Refresh-Token заголовках. Дальше клиент отправляет
Authorization: Bearer с access. Access действует 15 минут, refresh — день.
Токен подписи проверяет SimpleJWT. Подтверждение email — отдельный одноразовый
случайный токен в Redis, это не то же самое, что JWT.

Redis выполняет несколько разных задач:

- Кэш публичных списков площадок/тем: 120 секунд, ключ зависит от языка,
  параметров и поколения. После записи поколение меняется через on_commit.
- Язык пользователя: 300 секунд; при изменении ключ удаляется.
- Подтверждение email: 900 секунд, ключ построен по SHA256 токена, Lua атомарно
  читает и удаляет его. Повторное использование не проходит.
- Лимиты: Lua INCR + EXPIRE в фиксированном окне. Например, лимит записи брони
  применяется к пользователю; не следует доверять поддельному X-Forwarded-For.
- Брокер и результаты Celery находятся отдельно от кэша и security-состояния.

Список событий намеренно не кэшируется 120 секунд: время само может освободить
место без изменения строки, и кэш показывал бы старую доступность. Ошибка
публичного кэша допускает чтение из БД; ошибка Redis для чувствительной операции
даёт 503, чтобы не обойти лимит/проверку.

Коды: 200 успех чтения/изменения; 201 создано; 204 удалено без тела; 400 неверные
поля; 401 нет корректной авторизации; 403 прав недостаточно; 404 нет/скрыт объект;
409 бизнес-конфликт; 429 лимит, ждать Retry-After; 503 недоступна зависимость.
После commit сбой очереди может означать, что запись уже сохранена: сообщение
явно просит не повторять её вслепую. Защита от всех повторных доставок не заявлена.

## 10. Celery: что показать по каждому приложению

Beat — будильник/планировщик, worker — исполнитель, Redis — очередь.
`.delay()` ставит задачу, а не выполняет её внутри HTTP-ответа. transaction.on_commit
не даёт отправить уведомление о записи, которая затем откатится.

- auths: send_verification_email по регистрации/запросу; remind_unverified_users
  раз в час напоминает неподтверждённым старше 24 часов, с флагом отправки.
- venues: notify_closure_created при создании/изменении закрытия;
  remind_upcoming_closures раз в час напоминает о ближайших 24 часах.
- events: notify_event_change при переходе состояния;
  complete_finished_events раз в 60 секунд завершает прошедшие события.
- bookings: notify_booking_status при изменении брони;
  expire_pending_bookings раз в 60 секунд освобождает истёкшие pending-записи.
- reviews: notify_low_rating при низкой оценке;
  send_review_digest раз в день собирает ещё не отправленные отзывы организатору.

Файлы — `apps/<app>/tasks.py`, расписание — `settings/schedules.py`.
Для интеграционной проверки интервалы ускоряются только в отдельной временной
конфигурации. Не говорите, что production digest реально запланирован каждые 2 секунды.
Console backend не отправляет настоящие письма. Сбой после отправки и до
сохранения флага может дать повторное письмо: exactly-once/outbox здесь нет.

## 11. Как работает язык

EN/RU/KZ — значения профиля; Django использует en/ru/kk. Для анонимного запроса
поддерживается Accept-Language. После JWT-аутентификации берётся сохранённый язык
пользователя. Это сделано в LocalizedJWTAuthentication: обычный Django middleware
выполняется раньше DRF JWT и ещё не знает JWT-пользователя.

Поля name/title/description/body/reason хранятся отдельно на трёх языках.
LocalizedSerializer выбирает нужный текст; редактор может видеть переводы.
gettext и файлы locale/ru, locale/kk переводят ошибки, подписи, админку и письма.
Content-Language сообщает выбранный язык. finally деактивирует локаль после
запроса. ID, email, JSON-ключи и машинные статусы не переводятся искусственно.

## 12. Как читать и запускать тесты

Откройте `tests/test_final_contracts.py`: пагинация, фильтры, ошибки и переводы,
разделение входа/выхода, безопасные данные. `tests/test_final_discovery.py`:
темы, доступ, запрет удаления, M2M, SQL-статистика, истечение удержаний,
постоянный query budget, повторяемый seed. `tests/test_concurrency.py`:
два потока одновременно бронируют последнее место; проходит ровно один.

Остальные тесты проверяют Midterm/Endterm, задачи и безопасность. assertEqual
сравнивает факт с ожидаемым. TestCase создаёт временную БД и очищает изменения.
Проверки Redis используют выделенные DB 12–14; они не должны смотреть в рабочие
базы. База конкурентного теста тоже должна быть одноразовой.

```sh
DJANGO_SETTINGS_MODULE=settings.env.test python manage.py test tests.test_final_discovery
DJANGO_SETTINGS_MODULE=settings.env.test python manage.py test tests
EVENTHUB_TEST_DB_PORT=5492 DJANGO_SETTINGS_MODULE=settings.env.postgres_test python manage.py test tests
ruff check .
python manage.py makemigrations --check --dry-run
```

Последняя команда проверяет, что модель и миграции согласованы, а не создаёт
ненужные новые миграции. Точные результаты смотрите в final-verification.md.
Не называйте query-budget тест нагрузочным тестированием. Наличие 54 примеров
Postman также не означает 54 уникальных адреса или автоматический успешный прогон
всей коллекции: часть примеров показывает разные параметры одного адреса.

## 13. Короткая демонстрация

Подготовьте вкладку GitHub с веткой final, схему, Postman и терминал с тестом.
Сначала публичный GET events с topic=web и min_available=2, затем раскрыть
topics, venue_detail, reserved_seats, available_seats, average_rating.
Потом login reader, PATCH me с preferred_language=KZ и повторный GET с JWT:
покажите перевод и Content-Language. Верните EN перед продолжением речи.

Для тем: staff создаёт Topic с тремя именами; owner привязывает её к своему
draft-событию; GET с JWT владельца показывает вложенную тему. Публичное чтение
этого события доступно после публикации. Удаление связанной темы
даёт 409. После снятия связи с draft удаление даст 204. Чужой reader не может
редактировать тему: 403. ID берутся из ответов, не угадываются.

На доказательство блокировки откройте тест concurrent last seat и покажите
свежий PostgreSQL-прогон. Не пытайтесь объяснять транзакции только словом
«оптимизация»: объясните, что второй запрос ждёт, затем считает новый остаток.

## 14. Вопросы преподавателя: английский ответ и смысл

**What did you add for the final?** — “Translated event topics with M2M,
validated discovery filters, separate read/write serializers, custom pagination,
nested responses and SQL statistics, with regression tests.” Это конкретный
перечень, а не заявление, что весь проект появился только сейчас.

**Why two serializers?** — “Input contains writable fields and relation IDs;
output includes safe nested and computed data.” Клиент не назначает read-only
владельца, роль или статистику.

**Why use a service layer?** — “Services keep transactional business rules
consistent across API actions and scheduled jobs.” View обрабатывает HTTP,
service отвечает за корректное изменение состояния.

**What is N+1?** — “One query loads a list, then each row triggers another
relation query. select_related and prefetch_related remove those per-row queries.”

**Why not join every aggregate?** — “Independent reverse relations can multiply
rows. Correlated subqueries keep booking sums and review statistics independent.”

**What does OuterRef do?** — “It references the current event ID from the outer
query inside a correlated subquery.” Это связь внутреннего расчёта с Event.

**Why is average_rating null?** — “There are no reviews. Zero would look like
a real rating, although the allowed rating range is one to five.”

**How do you prevent overselling?** — “An atomic transaction locks the venue
and event before recalculating active reservations and saving a booking.”

**Does SQLite prove concurrency safety?** — “No. The row-lock test is executed
on PostgreSQL; SQLite does not implement the same locking semantics.”

**Why no event-list cache?** — “A pending hold can expire without a database
write. A cached seat count could stay stale until the cache TTL ends.”

**What if beat stops?** — “Expired holds no longer count immediately; beat
later updates their stored status and sends notifications.”

**Permission vs visibility?** — “The queryset limits visible records first;
explicit object permission checks validate access to the retrieved object.”

**Why forbid deleting a referenced topic?** — “It preserves event classification
history. A draft association can be removed before deleting an unused topic.”

**Why transaction.on_commit?** — “The notification is queued only after a
successful commit, so rolled-back changes are not announced.”

**What if the broker fails after commit?** — “The write may already be saved.
The API reports503 with an explicit message; blindly repeating the write is unsafe.
There is no durable outbox in this implementation.”

**Beat vs worker?** — “Beat schedules due tasks. Workers execute queued tasks.
Redis transports the messages.”

**TTL vs periodic interval?** — “TTL expires one Redis key. A beat interval
controls when a task is enqueued. They solve different problems.”

**How is a token consumed once?** — “A Lua script atomically gets and deletes
the hashed verification-token key.” Два запроса не получают один токен.

**How is language chosen with JWT?** — “The custom JWT authentication class
activates the stored preference after authentication; middleware alone runs too early.”

**Why reset locale?** — “A worker thread may handle another request. Cleanup
prevents the previous request's language from leaking.”

**Does the paginator replace filtering?** — “No. Visibility and validated
filters select records; pagination limits how many selected records are returned.”

**What does seed prove?** — “All models can be populated reproducibly with
meaningful linked data. Rerunning seed does not duplicate its fixtures.”

**What exactly did AI do?** — “AI assistance was used for implementation,
debugging, tests, documentation and explanations. I can show the delivered code,
verification and limitations; I am not claiming unaided authorship.” Не выдавайте
автоматически созданный код за только исправленные опечатки, если это неверно.

**Where are Actarum statistics?** — “No verified final-session records or
recordings are available. Access was blocked by project permissions; Git evidence
does not replace this course requirement.” Не называйте придуманные часы/спринты.

**Can you change it now?** — Сначала уточните требуемое поведение, найдите
соответствующий serializer/service/query, объясните ожидаемый результат. Затем
измените код и выполните относящийся к нему тест. Не меняйте случайные файлы.

## 15. Чего ещё нет и что нужно сделать самому

- Подтверждённого разрешения на solo/late defense и выполнения требования команды.
- Проверенных записей, эпиков, спринтов, статистики и скринкастов Actarum за финал.
  Прежняя роль Developer не позволяла управлять проектами; нужен администратор/
  преподаватель. Нельзя дублировать неподтверждённое создание вслепую.
- Загрузки презентации в Teams, присутствия на экзамене и оценки преподавателя.
- Отдельного пользовательского frontend, внешнего SMTP, боевого развёртывания,
  платежей и гарантии exactly-once/outbox. Они не заявлены как готовые функции.
- Подтверждения качества всех казахских переводов носителем языка и нагрузочного
  теста большого production-набора. Это пределы проверки, а не скрытые результаты.

Перед выходом: открыть PDF на том компьютере, проверить локальный запуск и
Postman, знать три новые функции в коде, прочитать английскую речь вслух,
загрузить требуемую презентацию до экзамена и честно согласовать незакрытые
организационные требования. Не рассчитывайте, что наличие файлов само по себе
означает допуск или успешную защиту.
