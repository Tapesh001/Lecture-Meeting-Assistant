from contextvars import ContextVar
from dataclasses import dataclass

from sqlalchemy.dialects.sqlite import insert
from sqlmodel import Session

from app.models import UsageTotals


@dataclass
class UsageContext:
    engine: object
    owner: str | None = None


# Threadpool endpoints and their background tasks inherit the request's context.
scope: ContextVar[UsageContext | None] = ContextVar("usage_scope", default=None)


def record_model_call():
    ctx = scope.get()
    if not ctx or not ctx.owner:
        return
    with Session(ctx.engine) as db:
        statement = insert(UsageTotals).values(owner_id=ctx.owner, api_calls=1, archived_seconds=0)
        db.execute(statement.on_conflict_do_update(index_elements=["owner_id"],
                   set_={"api_calls": UsageTotals.api_calls + 1}))
        db.commit()
