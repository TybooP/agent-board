from sqlalchemy import Engine, text

MIGRATIONS = (
    "alter table questions add column if not exists summary text "
    "not null default ''",
    "alter table questions add column if not exists waiting_since "
    "timestamp with time zone",
    "alter table questions add column if not exists mentioned boolean "
    "not null default false",
)


def apply_migrations(engine: Engine) -> None:
    with engine.begin() as connection:
        for statement in MIGRATIONS:
            connection.execute(text(statement))
