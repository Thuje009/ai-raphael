"""เทศกาล/วันสำคัญ: คำนวณว่าตอนนี้ควรทักอะไร (ไฟล์นี้ไม่เรียก LLM)"""
import datetime
import json
import os

from config import BASE_DIR

STATE_PATH = os.path.join(BASE_DIR, "occasion_state.json")   # จำว่าทักอะไรไปแล้ว ใส่ .gitignore ได้

# fixed=(เดือน, วัน) ซ้ำทุกปี | dates={ปี: (เดือน, วัน)} สำหรับวันตามจันทรคติ ต้องเติมปีใหม่เอง
# lead  = เริ่มทักล่วงหน้ากี่วัน
# wish  = แนวคำอวยพร (LLM จะเรียบเรียงเอง / ใช้ในประโยคสำรองด้วย จึงเขียนให้ต่อจาก "ขอให้" ได้)
# approx = วันที่อาจคลาดเคลื่อน ±1 วัน (ไม่พูดว่า "วันนี้คือ")
OCCASIONS = [
    {"key": "new_year", "name": "วันขึ้นปีใหม่", "fixed": (1, 1), "lead": 7,
     "wish": "สุขภาพแข็งแรง มีความสุข และโชคดีตลอดปี"},
    {"key": "valentine", "name": "วันวาเลนไทน์", "fixed": (2, 14), "lead": 3,
     "wish": "มีแต่ความรักและความอบอุ่นรอบตัว"},
    {"key": "songkran", "name": "วันสงกรานต์", "fixed": (4, 13), "lead": 5,
     "wish": "เดินทางปลอดภัย สุขภาพแข็งแรง และชุ่มฉ่ำใจตลอดเทศกาล"},
    {"key": "christmas", "name": "วันคริสต์มาส", "fixed": (12, 25), "lead": 3,
     "wish": "อบอุ่นและมีความสุขตลอดเทศกาล"},
    # วันตามจันทรคติ: เติมปีใหม่ทุกปี (เช็กกับประกาศทางการ แหล่งข้อมูลบางแห่งต่างกัน 1 วัน)
    {"key": "loy_krathong", "name": "วันลอยกระทง", "dates": {2027: (11, 14)}, "lead": 4, "approx": True,
     "wish": "ปล่อยเรื่องไม่สบายใจลอยไปกับสายน้ำ และมีแต่เรื่องดีๆ เข้ามา"},
]


def _personal(cfg):
    """วันเกิดผู้ใช้ (config.json: "birthday": "MM-DD") ถือเป็นเทศกาลส่วนตัว"""
    try:
        m, d = map(int, (cfg or {}).get("birthday", "").split("-"))
        datetime.date(2000, m, d)       # ตรวจว่าเป็นวันที่จริง
        return [{"key": "birthday", "name": "วันเกิดของผู้ใช้", "fixed": (m, d), "lead": 2,
                 "wish": "มีความสุข สุขภาพแข็งแรง และสมหวังทุกอย่าง", "personal": True}]
    except (ValueError, AttributeError):
        return []


def _rule_date(occ, year):
    try:
        m, d = occ["fixed"] if "fixed" in occ else occ["dates"][year]
        return datetime.date(year, m, d)
    except (KeyError, ValueError):
        return None


def _next_date(occ, today):
    for year in (today.year, today.year + 1):
        d = _rule_date(occ, year)
        if d and d >= today:
            return d
    if "dates" in occ:
        print(f"⚠️ [occasions] ยังไม่มีวัน{occ['name']}ของปี {today.year}/{today.year + 1} ใน occasions.py")
    return None


def _load():
    try:
        with open(STATE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def mark_done(mark):
    state = _load()
    state[mark] = datetime.date.today().isoformat()
    try:
        with open(STATE_PATH, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


def due_occasion(today=None, cfg=None):
    """คืนเทศกาลที่ใกล้ที่สุดที่ควรทักตอนนี้ (และยังไม่เคยทักช่วงนั้น) หรือ None
    ฟังก์ชันนี้ไม่บันทึกอะไร ให้เรียก mark_done(mark) หลังทักจริง"""
    today = today or datetime.date.today()
    state, best = _load(), None
    for occ in OCCASIONS + _personal(cfg):
        d = _next_date(occ, today)
        if d is None:
            continue
        days_left = (d - today).days
        if days_left > occ["lead"]:
            continue
        stage = "today" if days_left == 0 and not occ.get("approx") else "soon"
        mark = f"{occ['key']}:{d.year}:{stage}"
        if mark in state:
            continue                    # ช่วงนี้ทักไปแล้ว (soon และ today ทักอย่างละครั้ง)
        if best is None or days_left < best["days_left"]:
            best = {"occ": occ, "days_left": days_left, "stage": stage, "mark": mark}
    return best