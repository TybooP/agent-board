from sqlalchemy import Engine, text

MIGRATIONS = (
    "alter table questions add column if not exists summary text "
    "not null default ''",
    "alter table questions add column if not exists waiting_since "
    "timestamp with time zone",
    "alter table questions add column if not exists mentioned boolean "
    "not null default false",
    "alter table connections add column if not exists kind text "
    "not null default 'related'",
    "alter table connections drop constraint if exists "
    "connections_first_session_id_second_session_id_key",
    "create unique index if not exists connections_pair_kind on connections "
    "(first_session_id, second_session_id, kind)",
    "drop table if exists pending_replies",
    "update questions set status = 'escalated' where status = 'clarifying'",
)


def apply_migrations(engine: Engine) -> None:
    with engine.begin() as connection:
        for statement in MIGRATIONS:
            connection.execute(text(statement))
