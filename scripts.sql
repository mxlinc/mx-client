DROP SCHEMA prod CASCADE;

CREATE SCHEMA IF NOT EXISTS prod;

DROP TABLE IF EXISTS prod.user_table;

CREATE TABLE prod.user_table (
	id serial4 NOT NULL,
	username varchar(20) NOT NULL,
	is_active bool DEFAULT true NOT NULL,
	password_hash varchar(255) NOT NULL,
	user_role varchar(50) NOT NULL,
	full_name varchar(150) NULL,
	student_level varchar(50) NULL,
	hint varchar(255) NULL,
	CONSTRAINT user_table_pkey PRIMARY KEY (id),
	CONSTRAINT user_table_username_key UNIQUE (username)
);


DROP TABLE IF EXISTS prod.mx_packages;

CREATE TABLE prod.mx_packages ( 
    pack_id INT4 PRIMARY KEY, 
    pack_desc TEXT,
    pack_contents TEXT  -- pipe-delimited list of work_ids ordered by work_rank
);

DROP TABLE IF EXISTS prod.repo;

CREATE TABLE prod.repo (
    work_id VARCHAR(20) PRIMARY KEY,
    work_title TEXT NULL,
    work_level TEXT NULL,
    work_name TEXT NULL,
    work_filename TEXT NULL,
    work_link TEXT NOT NULL
);


DROP TABLE IF EXISTS prod.user_works;

CREATE TABLE prod.user_works (
    username       VARCHAR(20) NOT NULL,
    pack_id        INT4 NOT NULL,
    work_id        VARCHAR(20) NOT NULL,
    work_level     TEXT,
    work_name      TEXT,
    work_link      TEXT,
    work_rank      INT4,
    pack_desc      TEXT,
    submitted_at   TIMESTAMP NULL,
    work_score     VARCHAR(20) NULL,
    incorrect      VARCHAR(100) NULL,
    work_views     INT NULL,
    work_status    VARCHAR(10) NOT NULL DEFAULT 'future'
                   CHECK (work_status IN ('assigned', 'next', 'future', 'done', 'archived')),
    last_updated   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT user_work_pkey PRIMARY KEY (username, pack_id, work_id)
);
