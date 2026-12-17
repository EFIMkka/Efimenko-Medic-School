-- MySQL 8+ schema and demonstration data for a new, empty medic_school database.
-- Seed passwords are intentionally disabled. Set them with BOOTSTRAP_ADMIN_PASSWORD
-- or `python -m backend.app.cli set-password <username>` before signing in.
SET NAMES utf8mb4;
SET time_zone = '+00:00';

CREATE TABLE IF NOT EXISTS accounts (
  id BIGINT NOT NULL AUTO_INCREMENT,
  username VARCHAR(32) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  full_name VARCHAR(120) NOT NULL DEFAULT 'Новый пользователь',
  bio TEXT NOT NULL,
  avatar_blob LONGBLOB NULL,
  avatar_content_type VARCHAR(80) NULL,
  is_admin BOOLEAN NOT NULL DEFAULT FALSE,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id),
  UNIQUE KEY uq_accounts_username (username),
  KEY ix_accounts_username (username),
  KEY ix_accounts_is_admin (is_admin)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS tasks (
  id BIGINT NOT NULL AUTO_INCREMENT,
  title VARCHAR(180) NOT NULL,
  topic VARCHAR(100) NOT NULL,
  description TEXT NOT NULL,
  options JSON NOT NULL,
  correct_answer INT NOT NULL,
  explanation TEXT NOT NULL,
  difficulty INT NOT NULL DEFAULT 1,
  solvability INT NOT NULL DEFAULT 50,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id),
  KEY ix_tasks_title (title),
  KEY ix_tasks_topic (topic)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS submissions (
  id BIGINT NOT NULL AUTO_INCREMENT,
  account_id BIGINT NOT NULL,
  task_id BIGINT NOT NULL,
  selected_option INT NOT NULL,
  response_text TEXT NOT NULL,
  is_correct BOOLEAN NOT NULL,
  submitted_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id),
  UNIQUE KEY uq_submission_account_task (account_id, task_id),
  KEY ix_submissions_account_id (account_id),
  KEY ix_submissions_task_id (task_id),
  CONSTRAINT fk_submissions_account FOREIGN KEY (account_id) REFERENCES accounts (id) ON DELETE CASCADE,
  CONSTRAINT fk_submissions_task FOREIGN KEY (task_id) REFERENCES tasks (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS forum_topics (
  id BIGINT NOT NULL AUTO_INCREMENT,
  title VARCHAR(180) NOT NULL,
  body TEXT NOT NULL,
  author_id BIGINT NOT NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id),
  KEY ix_forum_topics_title (title),
  KEY ix_forum_topics_author_id (author_id),
  CONSTRAINT fk_forum_topics_author FOREIGN KEY (author_id) REFERENCES accounts (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS forum_comments (
  id BIGINT NOT NULL AUTO_INCREMENT,
  topic_id BIGINT NOT NULL,
  author_id BIGINT NOT NULL,
  body TEXT NOT NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id),
  KEY ix_forum_comments_topic_id (topic_id),
  KEY ix_forum_comments_author_id (author_id),
  CONSTRAINT fk_forum_comments_topic FOREIGN KEY (topic_id) REFERENCES forum_topics (id) ON DELETE CASCADE,
  CONSTRAINT fk_forum_comments_author FOREIGN KEY (author_id) REFERENCES accounts (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO accounts (id, username, password_hash, full_name, bio, is_admin, is_active) VALUES
  (1, 'admin', '!set-a-password-before-first-login', 'Администратор Medical School', 'Администратор учебной платформы.', TRUE, TRUE),
  (2, 'anna', '!set-a-password-before-first-login', 'Анна Смирнова', 'Интересуюсь клиническими задачами.', FALSE, TRUE),
  (3, 'boris', '!set-a-password-before-first-login', 'Борис Иванов', 'Изучаю диагностику и доказательную медицину.', FALSE, TRUE),
  (4, 'vera', '!set-a-password-before-first-login', 'Вера Петрова', 'Участник учебного сообщества.', FALSE, TRUE),
  (5, 'dmitry', '!set-a-password-before-first-login', 'Дмитрий Соколов', 'Практикуюсь в разборе учебных случаев.', FALSE, TRUE),
  (6, 'elena', '!set-a-password-before-first-login', 'Елена Кузнецова', 'Изучаю материалы Medical School.', FALSE, TRUE);

INSERT INTO tasks
  (id, title, topic, description, options, correct_answer, explanation, difficulty, solvability)
VALUES
  (1, 'Первичный осмотр пациента', 'Общая медицина', 'Учебная задача: выберите следующий шаг на основании исходных данных.', JSON_ARRAY('Собрать анамнез', 'Назначить обследование', 'Оценить жизненные показатели', 'Обсудить план наблюдения'), 0, 'Начните с систематизированного сбора информации.', 10, 78),
  (2, 'Дифференциальная диагностика', 'Диагностика', 'Учебная задача: выберите подход к сравнению возможных причин.', JSON_ARRAY('Сопоставить клинические признаки', 'Оценить только один симптом', 'Пропустить уточняющие вопросы', 'Не учитывать контекст'), 0, 'Сопоставьте все признаки и обстоятельства случая.', 25, 65),
  (3, 'Интерпретация результатов', 'Диагностика', 'Учебная задача: определите способ оценки результата исследования.', JSON_ARRAY('Сравнить с референсами и контекстом', 'Оценить изолированное число', 'Игнорировать качество образца', 'Отложить оценку без причины'), 0, 'Интерпретация требует сопоставления с клиническим контекстом.', 30, 59),
  (4, 'Тактика ведения случая', 'Общая медицина', 'Учебная задача: выберите следующий шаг командного обсуждения.', JSON_ARRAY('Уточнить цели и риски', 'Не сообщать о сомнениях', 'Игнорировать предпочтения пациента', 'Отказаться от плана наблюдения'), 0, 'Решение должно учитывать цели, риски и совместное обсуждение.', 40, 54),
  (5, 'Оценка клинической ситуации', 'Общая медицина', 'Учебная задача: определите, что следует проверить в первую очередь.', JSON_ARRAY('Полноту и достоверность данных', 'Только порядок записи', 'Не связанные сведения', 'Второстепенные детали'), 0, 'Проверьте полноту и достоверность исходных данных.', 20, 72),
  (6, 'План обследования', 'Диагностика', 'Учебная задача: выберите принцип составления плана обследования.', JSON_ARRAY('Соотнести исследования с вопросом', 'Назначить всё доступное', 'Не учитывать ограничения', 'Не обсуждать цель'), 0, 'Каждое исследование должно отвечать на клинический вопрос.', 50, 42),
  (7, 'Основы профилактики', 'Профилактика', 'Учебная задача: выберите подход к профилактическому разговору.', JSON_ARRAY('Обсудить индивидуальные факторы', 'Давать универсальные обещания', 'Не выслушивать вопросы', 'Игнорировать согласие'), 0, 'Учитывайте индивидуальные факторы и предпочтения.', 15, 83),
  (8, 'Разбор клинического случая', 'Общая медицина', 'Учебная задача: выберите порядок командного разбора.', JSON_ARRAY('Факты, вопросы, гипотезы, выводы', 'Выводы без исходных данных', 'Обсудить только финальный ответ', 'Игнорировать неопределённость'), 0, 'Отделяйте факты от гипотез и обсуждайте неопределённость.', 45, 49),
  (9, 'Алгоритм принятия решения', 'Диагностика', 'Учебная задача: выберите завершающий этап алгоритма.', JSON_ARRAY('Проверить результат и план наблюдения', 'Не фиксировать решение', 'Пропустить оценку результата', 'Не возвращаться к гипотезе'), 0, 'После решения важно проверить результат и дальнейший план.', 55, 37),
  (10, 'Последовательность действий', 'Профилактика', 'Учебная задача: выберите полезный шаг при обсуждении профилактики.', JSON_ARRAY('Согласовать понятные следующие шаги', 'Не проверять понимание', 'Оставить вопросы без ответа', 'Исключить совместное решение'), 0, 'Согласуйте понятные дальнейшие действия и проверьте понимание.', 12, 88);

INSERT INTO submissions (id, account_id, task_id, selected_option, response_text, is_correct, submitted_at) VALUES
  (1, 2, 1, 0, 'Сначала уточню исходные данные.', TRUE, '2026-01-03 09:00:00'),
  (2, 3, 1, 0, 'Проверю доступную информацию.', TRUE, '2026-01-04 10:15:00'),
  (3, 3, 2, 0, 'Сопоставлю признаки.', TRUE, '2026-01-04 10:25:00'),
  (4, 3, 3, 0, '', TRUE, '2026-01-04 10:35:00'),
  (5, 4, 1, 0, '', TRUE, '2026-01-05 11:00:00'),
  (6, 4, 2, 0, '', TRUE, '2026-01-05 11:10:00'),
  (7, 4, 3, 0, '', TRUE, '2026-01-05 11:20:00'),
  (8, 4, 4, 0, '', TRUE, '2026-01-05 11:30:00'),
  (9, 4, 5, 0, '', TRUE, '2026-01-05 11:40:00'),
  (10, 5, 1, 0, '', TRUE, '2026-01-06 12:00:00'),
  (11, 5, 2, 0, '', TRUE, '2026-01-06 12:10:00'),
  (12, 5, 3, 0, '', TRUE, '2026-01-06 12:20:00'),
  (13, 5, 4, 0, '', TRUE, '2026-01-06 12:30:00'),
  (14, 5, 5, 0, '', TRUE, '2026-01-06 12:40:00'),
  (15, 5, 6, 0, '', TRUE, '2026-01-06 12:50:00'),
  (16, 5, 7, 0, '', TRUE, '2026-01-06 13:00:00'),
  (17, 6, 1, 0, '', TRUE, '2026-01-07 13:00:00'),
  (18, 6, 2, 0, '', TRUE, '2026-01-07 13:10:00'),
  (19, 6, 3, 0, '', TRUE, '2026-01-07 13:20:00'),
  (20, 6, 4, 0, '', TRUE, '2026-01-07 13:30:00'),
  (21, 6, 5, 0, '', TRUE, '2026-01-07 13:40:00'),
  (22, 6, 6, 0, '', TRUE, '2026-01-07 13:50:00'),
  (23, 6, 7, 0, '', TRUE, '2026-01-07 14:00:00'),
  (24, 6, 8, 0, '', TRUE, '2026-01-07 14:10:00'),
  (25, 6, 9, 0, '', TRUE, '2026-01-07 14:20:00'),
  (26, 6, 10, 0, '', TRUE, '2026-01-07 14:30:00');

INSERT INTO forum_topics (id, title, body, author_id, created_at, updated_at) VALUES
  (1, 'Обсуждение учебного разбора', 'Как вы структурируете обсуждение сложной учебной темы?', 2, '2026-01-08 09:00:00', '2026-01-08 09:00:00'),
  (2, 'Подготовка к задачам', 'Поделитесь подходами к систематической подготовке и повторению материала.', 4, '2026-01-09 10:00:00', '2026-01-09 10:00:00'),
  (3, 'Полезные учебные материалы', 'Какие открытые учебные материалы помогли вам в освоении новых тем?', 5, '2026-01-10 11:00:00', '2026-01-10 11:00:00');

INSERT INTO forum_comments (id, topic_id, author_id, body, created_at) VALUES
  (1, 1, 3, 'Мне помогает сначала записать факты и вопросы.', '2026-01-08 10:00:00'),
  (2, 2, 2, 'Стараюсь разбирать небольшие темы регулярно.', '2026-01-09 12:00:00'),
  (3, 2, 3, 'Полезно возвращаться к объяснению после решения.', '2026-01-09 13:00:00'),
  (4, 3, 2, 'Открытые рекомендации и учебники — хорошая отправная точка.', '2026-01-10 12:00:00'),
  (5, 3, 3, 'Добавлю материалы университетских библиотек.', '2026-01-10 13:00:00'),
  (6, 3, 6, 'Спасибо, соберу ссылки в отдельный список.', '2026-01-10 14:00:00');

ALTER TABLE accounts AUTO_INCREMENT = 7;
ALTER TABLE tasks AUTO_INCREMENT = 11;
ALTER TABLE submissions AUTO_INCREMENT = 27;
ALTER TABLE forum_topics AUTO_INCREMENT = 4;
ALTER TABLE forum_comments AUTO_INCREMENT = 7;
