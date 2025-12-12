from datetime import date, timedelta
import json

def next_seven_days():
    today = date.today()
    return [today + timedelta(days=i) for i in range(7)]

def parse_availability_json(availability_json):
    if not availability_json:
        return {}
    try:
        return json.loads(availability_json)
    except Exception:
        return {}

def serialize_availability(availability_dict):
    return json.dumps(availability_dict)
