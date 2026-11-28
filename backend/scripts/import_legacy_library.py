"""Local operator command to assign recordings created before accounts existed."""
import argparse
import time

from sqlalchemy import text
from sqlmodel import Session, select

from app.db import engine
from app.models import Account, Job, Lecture


def assign(database, email):
    with Session(database) as db:
        db.execute(text("BEGIN IMMEDIATE"))
        account = db.exec(select(Account).where(Account.email == email.strip().casefold())).first()
        if not account:
            raise ValueError("Create the destination account first.")
        rows = db.exec(select(Lecture).where(Lecture.owner_id.is_(None))).all()
        for row in rows:
            row.owner_id = account.id
            row.created_at = row.created_at or int(time.time())
        # Preserve deduplication when this account uploads an imported recording again.
        for job_id in {row.job_id for row in rows}:
            job = db.get(Job, job_id)
            scoped_digest = account.id + ":" + job.digest
            owners = db.exec(select(Lecture.owner_id).where(Lecture.job_id == job_id)).all()
            if set(owners) == {account.id} and not db.exec(select(Job.id).where(Job.digest == scoped_digest)).first():
                job.digest = scoped_digest
        db.commit()
        return len(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", required=True)
    try:
        print(f"Assigned {assign(engine, parser.parse_args().email)} previously unowned recordings.")
    except ValueError as exc:
        parser.exit(1, str(exc) + "\n")
