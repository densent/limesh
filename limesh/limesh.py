from datetime import datetime, date, timedelta
from schoolmospy import StudentClient
from pathlib import Path
import asyncio
import httpx
import json

def load_user_info(path: str = "user_profile_info.txt") -> dict:
    file = Path(path)
    if not file.exists():
        raise FileNotFoundError(f"Файл {path} не найден. Создайте его с полями token и profile_id.")

    info = {}
    for line in file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        info[key.strip()] = value.strip()

    if "token" not in info or "profile_id" not in info:
        raise ValueError("В файле должны быть указаны token и profile_id")

    info["profile_id"] = int(info["profile_id"])
    return info


user = load_user_info()
client = StudentClient(
    token=user["token"],
    profile_id=user["profile_id"]
)

async def get_me_raw(client):
    url = f"{client.base_url}/api/family/web/v1/profile"
    headers = client.headers

    async with httpx.AsyncClient(headers=headers, timeout=client.timeout) as http_client:
        resp = await http_client.get(url)
        if resp.status_code == 200:
            return resp.json()
        else:
            text = await resp.aread()
            raise Exception(f"Ошибка получения профиля: {resp.status_code} - {text.decode()}")

async def get_schedule(client):

    raw_profile = await get_me_raw(client)
    children = raw_profile.get("children", [])
    if not children:
        raise Exception("В профиле нет данных о детях")
    contingent_guid = children[0].get("contingent_guid")

    today = date.today()

    events = await client.events.get(
        from_date=datetime(today.year, today.month, today.day),
        to_date=datetime(today.year, today.month, today.day),
        contingent_guid=contingent_guid
    )

    structured = []
    for event in events.response:
        hw = event.homework if isinstance(event.homework, dict) else {}
        hw_desc = hw.get("descriptions", [])

        item = {
            "subject": event.subject_name,
            "start": event.start_at,
            "finish": event.finish_at,
            "room": f"{event.room_name} ({event.room_number})" if event.room_number else event.room_name,
            "cancelled": event.cancelled,
            "replaced": event.replaced,
            "lesson_type": event.lesson_type,
            "homework": "; ".join(hw_desc) if hw_desc else "не задано",
        }
        structured.append(item)

    return structured


async def homeworks(delta):
    today = date.today()
    next_today = date.today() + timedelta(days=delta)

    homeworks_obj = await client.homeworks.get(
        from_date=datetime(today.year, today.month, today.day),
        to_date=datetime(next_today.year, next_today.month, next_today.day)
    )
    return homeworks_obj.payload

async def info_profile(client):
    raw_profile = await get_me_raw(client)

    profile_data = raw_profile.get("profile", {})
    first_name = profile_data.get("first_name", "")
    last_name = profile_data.get("last_name", "")
    email = profile_data.get("email")
    
    print(f"Имя: {first_name} {last_name}")
    print(f"Email: {email if email else 'не указан'}")

def structure_homeworks(payload):
    result = []
    for hw in payload:
        tests = []
        files = []
        theory = []

        for m in hw.materials:
            if m.type == 'test_spec_binding':
                tests.append({
                    "title": m.title,
                    "uuid": m.uuid,
                    "action": m.action_name,
                })
            elif m.type == 'attachments':
                urls = [u.url for u in m.urls] if m.urls else []
                files.append({
                    "title": m.title,
                    "urls": urls,
                })
            elif m.type in ('atomic_object', 'fizikon_module'):
                theory.append({
                    "title": m.title,
                    "type": m.type_name,
                    "action": m.action_name,
                })

        result.append({
            "subject": hw.subject_name,
            "date": hw.date,
            "lesson_time": hw.lesson_date_time,
            "description": hw.description,
            "is_done": hw.is_done,
            "homework_id": hw.homework_id,
            "homework_entry_id": hw.homework_entry_id,
            "tests": tests,
            "files": files,
            "theory": theory,
        })
    return result

structured = structure_homeworks(asyncio.run(homeworks(1)))
print(json.dumps(structured, ensure_ascii=False, indent=2))
print("___________________________________________________")
asyncio.run(info_profile(client))
print("___________________________________________________")
schedule = asyncio.run(get_schedule(client))
print(json.dumps(schedule, ensure_ascii=False, indent=2))

