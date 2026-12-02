FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

COPY hotel_system/pyproject.toml hotel_system/uv.lock ./
RUN uv sync --frozen --no-dev

COPY hotel_system/ ./

EXPOSE 8000

CMD ["sh", "-c", "uv run python manage.py migrate --noinput && uv run python -c '\nimport os, django, pymysql\nfrom pymysql.constants import CLIENT\nos.environ.setdefault(\"DJANGO_SETTINGS_MODULE\", \"hotel_system.settings\")\ndjango.setup()\nfrom django.contrib.auth import get_user_model\nfrom hotel.models import RoomType\nUser = get_user_model()\nif not User.objects.filter(username=\"admin\").exists():\n    User.objects.create_superuser(\"admin\", \"admin@example.com\", \"admin123\")\nif not RoomType.objects.exists():\n    conn = pymysql.connect(host=os.environ[\"DB_HOST\"], port=int(os.environ[\"DB_PORT\"]), user=os.environ[\"DB_USER\"], password=os.environ[\"DB_PASSWORD\"], database=os.environ[\"DB_NAME\"], client_flag=CLIENT.MULTI_STATEMENTS)\n    with conn.cursor() as cur:\n        cur.execute(open(\"seed_data.sql\").read())\n        while cur.nextset():\n            pass\n    conn.commit()\n    conn.close()\n' && exec uv run python manage.py runserver 0.0.0.0:8000"]
