from datetime import datetime, date, timedelta
from schoolmospy import StudentClient
import asyncio
import aiohttp
import httpx
import json

client = StudentClient(
        token="eyJhbGciOiJSUzI1NiJ9.eyJzdWIiOiIyNjg0NTk0Iiwic2NwIjoib3BlbmlkIHByb2ZpbGUiLCJuYmYiOjE3OTY3Mzg0NjMsIm1zaCI6IjZiMmVmZmE1LTBlNDAtNDI3Yy1iZWFlLWY2NzdlYWRlY2UwMCIsImF0aCI6InN1ZGlyIiwiaXNzIjoiaHR0cHM6XC9cL3NjaG9vbC5tb3MucnUiLCJybHMiOiJ7MTpbMjA6MjpbXSwzMDo0OltdLDQwOjE6W10sMTQ3OjY1OltdLDE4MzoxNjpbXSwyMTE6MTk6W10sNDE1OjYxOltdLDUyNTo0NDpbXSw1MzM6NDg6W10sNjQwOjc4OltdXX0iLCJleHAiOjE3OTY3NjcyNjMsImlhdCI6MTc5NjczODQ2MywianRpIjoiODA2NzgxMWItYTM2ZC00MGI0LWE3ODEtMWJhMzZkNDBiNDIwIiwic3NvIjoiM2YxYzlhNWMtNDNiYS00MTI2LTkyNzctNTdmY2I5YWQzYWQ4In0.a-w0YctqJtXgzj8JKMmcx7SpchKN1v-VoyZwRF8IBVMPgwmuNP0ACGLF7wmVd9kMMhIF8Q2zwbXG-IohUCvWDjDAZPx-y14rkH4kyVRly0eQepPMqR_w9W6nA9-Tj5Wpw8EJkbmKRx0RLCJDOLpmh4KyzLNUkC4Ws4jwQaTkG5IZwQzNT7ysi-fAavh0RZ7FI1FZou5bOiRNlu5MXRgtvo_Zh4fS0d0ogciDM6SDt6Mzw3Fih7ZmGxK7tbNtegaxWbT5qnJSKkWs7gA2iyEnd-PdNpMu1-W6mbsGF0NFt1k54TFe-o-U2tkOp3v6wgKADW5XzZxF70oS5lninarWPA",
        profile_id=13695495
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
    contingent_guid = raw_profile.children[0].contingent_guid

    today = date.today()

    events = await client.events.get(
        from_date=datetime(today.year, today.month, today.day),
        to_date=datetime(today.year, today.month, today.day),
        contingent_guid=contingent_guid
    )

    for event in events.response:
        print(f"Предмет: {event.subject_name}")
        print(f"Время: {event.begin_time} - {event.end_time}")
        print(f"Кабинет: {event.room_name}")
        print("---")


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
asyncio.run(info_profile(client))
asyncio.run(get_schedule(client))
