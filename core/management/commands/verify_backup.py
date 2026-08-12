import sqlite3
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "只读检查SQLite备份完整性和项目表。"

    def add_arguments(self, parser):
        parser.add_argument("path")

    def handle(self, *args, **options):
        path = Path(options["path"]).resolve()
        if not path.is_file():
            raise CommandError(f"备份文件不存在：{path}")
        connection = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
        try:
            integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
            if integrity != "ok":
                raise CommandError(f"完整性检查失败：{integrity}")
            count = connection.execute(
                "SELECT COUNT(*) FROM projects_project"
            ).fetchone()[0]
        except sqlite3.DatabaseError as exc:
            raise CommandError(f"备份验证失败：{exc}") from exc
        finally:
            connection.close()
        self.stdout.write(self.style.SUCCESS(f"验证通过，项目数：{count}"))
