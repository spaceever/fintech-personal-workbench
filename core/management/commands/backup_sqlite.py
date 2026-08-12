import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = "在线备份SQLite数据库，并清理30天前的备份。"

    def handle(self, *args, **options):
        backup_dir = Path(settings.FINTECH_BACKUP_DIR)
        backup_dir.mkdir(parents=True, exist_ok=True)
        destination = backup_dir / f"fintech-{datetime.now():%Y%m%d-%H%M%S}.sqlite3"
        connection.ensure_connection()
        target = sqlite3.connect(destination)
        try:
            with target:
                connection.connection.backup(target)
        finally:
            target.close()
        cutoff = datetime.now() - timedelta(days=30)
        for path in backup_dir.glob("fintech-*.sqlite3"):
            if path != destination and datetime.fromtimestamp(path.stat().st_mtime) < cutoff:
                path.unlink()
        self.stdout.write(self.style.SUCCESS(str(destination)))
