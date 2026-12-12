"""Ops Deadline Tracker — core logic.

Reads tasks from a CSV with columns: id, client, task, owner, due_date (YYYY-MM-DD), status
(status is 'open' or 'done'). Classifies each open task by deadline and
generates a short follow-up draft for anything that needs chasing.

Run:  python tracker.py --demo          # sample tasks relative to today
      python tracker.py tasks.csv       # your own CSV, as of today
      python tracker.py tasks.csv --today 2026-10-28
"""
import argparse
import csv
from dataclasses import dataclass
from datetime import date, timedelta


@dataclass
class Task:
    id: str
    client: str
    task: str
    owner: str
    due: date
    done: bool

    def sla_status(self, today: date) -> str:
        if self.done:
            return "completed"
        if self.due < today:
            return "overdue"
        if self.due == today:
            return "due_today"
        if self.due <= today + timedelta(days=3):
            return "due_soon"
        return "on_track"

    def follow_up_draft(self, today: date) -> str:
        status = self.sla_status(today)
        if status == "overdue":
            days = (today - self.due).days
            return (f"Hi {self.client} team — following up on '{self.task}'. "
                    f"It was due {self.due} ({days} day(s) ago). "
                    f"Could you share an updated ETA today?")
        if status == "due_today":
            return (f"Hi {self.client} team — quick check on '{self.task}', "
                    f"due today ({self.due}). Is it on track to close today?")
        if status == "due_soon":
            return (f"Hi {self.client} team — '{self.task}' is due {self.due}. "
                    f"Just confirming there is nothing blocking it.")
        return ""


REQUIRED_COLUMNS = {"id", "client", "task", "owner", "due_date", "status"}


def load_tasks(path: str) -> list[Task]:
    """Load tasks, raising ValueError with the row number on bad input."""
    tasks = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"missing CSV columns: {', '.join(sorted(missing))}")
        for lineno, row in enumerate(reader, start=2):
            if not any((v or "").strip() for v in row.values()):
                continue  # skip blank lines
            try:
                due = date.fromisoformat((row["due_date"] or "").strip())
            except ValueError:
                raise ValueError(
                    f"row {lineno}: invalid due_date {row['due_date']!r} "
                    "(expected YYYY-MM-DD)") from None
            tasks.append(Task(
                id=(row["id"] or "").strip(), client=(row["client"] or "").strip(),
                task=(row["task"] or "").strip(), owner=(row["owner"] or "").strip(),
                due=due,
                done=(row["status"] or "").strip().lower() == "done",
            ))
    return tasks


def demo_tasks(today: date) -> list[Task]:
    """Sample tasks dated relative to ``today``.

    The bundled tasks.csv has fixed Dec 2026 dates, so a few weeks
    later every open row reads as overdue. Demo tasks are generated
    relative to today instead, so the mix below (overdue, due today,
    due soon, on track, completed) looks the same whenever it is run.
    """
    rows = [
        # (id, client, task, owner, days from today, done)
        ("1", "Acme Media", "Deliver edited property photos", "Bassam", -2, False),
        ("2", "Northwind Realty", "Confirm vendor invoice payment", "Bassam", -1, False),
        ("3", "Harbor Homes", "Send weekly status report", "Bassam", 0, False),
        ("4", "BluePeak Studios", "Close onboarding checklist", "Bassam", 2, False),
        ("5", "City Events Co", "Finalise attendee list", "Bassam", 7, False),
        ("6", "Acme Media", "Archive completed shoot files", "Bassam", -5, True),
    ]
    return [Task(id=row_id, client=client, task=task, owner=owner,
                 due=today + timedelta(days=offset), done=done)
            for row_id, client, task, owner, offset, done in rows]


def summary(tasks: list[Task], today: date) -> dict:
    counts = {"overdue": 0, "due_today": 0, "due_soon": 0,
              "on_track": 0, "completed": 0}
    for t in tasks:
        counts[t.sla_status(today)] += 1
    return counts


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(
        description="Classify tasks by deadline and draft follow-ups.")
    parser.add_argument("path", nargs="?", default="tasks.csv",
                        help="CSV file to read (default: tasks.csv); "
                             "ignored with --demo")
    parser.add_argument("--demo", action="store_true",
                        help="use sample tasks dated relative to today "
                             "instead of reading a CSV file")
    parser.add_argument("--today", default=None, metavar="YYYY-MM-DD",
                        help="reference date (default: today)")
    args = parser.parse_args(argv)

    try:
        today = date.fromisoformat(args.today) if args.today else date.today()
    except ValueError:
        parser.error(f"invalid --today date {args.today!r} "
                     "(expected YYYY-MM-DD)")
    try:
        tasks = demo_tasks(today) if args.demo else load_tasks(args.path)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Tasks: {len(tasks)}  |  Today: {today}")
    print("Summary:", summary(tasks, today))
    print()
    for t in sorted(tasks, key=lambda x: x.due):
        print(f"[{t.sla_status(today):>10}] {t.due}  {t.client} — {t.task} (owner: {t.owner})")
        draft = t.follow_up_draft(today)
        if draft:
            print(f"             Draft: {draft}")


if __name__ == "__main__":
    main()
