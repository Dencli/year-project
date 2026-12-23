from alembic import context
from app.db import engine
from app.models import Prediction

target_metadata = Prediction.metadata


def run_migrations() -> None:
    if context.is_offline_mode():
        context.configure(
            url=engine.url.render_as_string(hide_password=False),
            target_metadata=target_metadata,
            literal_binds=True,
        )
        with context.begin_transaction():
            context.run_migrations()
    else:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata)
            with context.begin_transaction():
                context.run_migrations()


run_migrations()
