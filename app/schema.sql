-- 失物招领智能匹配系统 数据库结构（SQLite）
-- 表 1：用户
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    real_name     TEXT NOT NULL DEFAULT '',
    student_id    TEXT NOT NULL DEFAULT '',
    phone         TEXT NOT NULL DEFAULT '',
    role          TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
    created_at    TEXT NOT NULL
);

-- 表 2：失物/招领信息
CREATE TABLE IF NOT EXISTS items (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL,
    type            TEXT NOT NULL CHECK (type IN ('lost', 'found')),
    title           TEXT NOT NULL,
    category        TEXT NOT NULL,
    color           TEXT NOT NULL DEFAULT '其他',
    location        TEXT NOT NULL,
    event_time      TEXT NOT NULL,
    description     TEXT NOT NULL DEFAULT '',
    image           TEXT NOT NULL DEFAULT '',
    verify_question TEXT NOT NULL DEFAULT '',
    verify_answer   TEXT NOT NULL DEFAULT '',
    status          TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'claiming', 'closed')),
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id)
);

-- 表 3：智能匹配记录（统一以 lost_item_id 指向寻物、found_item_id 指向招领）
CREATE TABLE IF NOT EXISTS matches (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    lost_item_id    INTEGER NOT NULL,
    found_item_id   INTEGER NOT NULL,
    score           REAL NOT NULL,
    text_score      REAL NOT NULL DEFAULT 0,
    category_score  REAL NOT NULL DEFAULT 0,
    color_score     REAL NOT NULL DEFAULT 0,
    location_score  REAL NOT NULL DEFAULT 0,
    time_score      REAL NOT NULL DEFAULT 0,
    reasons         TEXT NOT NULL DEFAULT '',
    created_at      TEXT NOT NULL,
    UNIQUE (lost_item_id, found_item_id),
    FOREIGN KEY (lost_item_id) REFERENCES items (id),
    FOREIGN KEY (found_item_id) REFERENCES items (id)
);

-- 表 4：认领申请
CREATE TABLE IF NOT EXISTS claims (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id      INTEGER NOT NULL,
    applicant_id INTEGER NOT NULL,
    message      TEXT NOT NULL DEFAULT '',
    verify_input TEXT NOT NULL DEFAULT '',
    status       TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
    review_note  TEXT NOT NULL DEFAULT '',
    created_at   TEXT NOT NULL,
    reviewed_at  TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (item_id) REFERENCES items (id),
    FOREIGN KEY (applicant_id) REFERENCES users (id)
);

CREATE INDEX IF NOT EXISTS idx_items_type_status ON items (type, status);
CREATE INDEX IF NOT EXISTS idx_items_category ON items (category);
CREATE INDEX IF NOT EXISTS idx_items_user ON items (user_id);
CREATE INDEX IF NOT EXISTS idx_matches_score ON matches (score DESC);
CREATE INDEX IF NOT EXISTS idx_claims_item ON claims (item_id, status);
CREATE INDEX IF NOT EXISTS idx_claims_applicant ON claims (applicant_id);
