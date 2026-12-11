import json
import os
from datetime import date
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="FitTracker — Upper/Lower & Macros",
    page_icon="💪",
    layout="centered",
)

DATA_FILE = "workout_nutrition_data.json"

DEFAULT_SCHEDULE = {
    "السبت": {"type": "Upper", "focus": "صدر + ظهر + أكتاف + ذراعين"},
    "الأحد": {"type": "Lower", "focus": "أرجل أمامية/خلفية + سمانة + بطن"},
    "الإثنين": {"type": "Rest / Walk", "focus": "راحة أو مشي خفيف 20-40 دقيقة"},
    "الثلاثاء": {"type": "Upper", "focus": "صدر + ظهر + أكتاف + ذراعين"},
    "الأربعاء": {"type": "Lower", "focus": "أرجل أمامية/خلفية + سمانة + بطن"},
    "الخميس": {"type": "Rest / Walk", "focus": "راحة أو تعافي نشط"},
    "الجمعة": {"type": "Rest", "focus": "راحة كاملة واستشفاء"},
}

FOOD_DB = {
    "بيضة واحدة كبيرة (مسلوقة أو مقلاة خفيفة)": {"cal": 72, "pro": 6.3},
    "ملعقة صغيرة زيت زيتون / زيت طبخ (5 مل)": {"cal": 40, "pro": 0.0},
    "ملعقة كبيرة زيت زيتون / زيت طبخ (15 مل)": {"cal": 120, "pro": 0.0},
    "صحن حساء خضار / عدس متوسط (250 مل)": {"cal": 140, "pro": 7.0},
    "صدر أو فخذ دجاج مطبوخ (100 غ بدون جلد)": {"cal": 175, "pro": 27.0},
    "عدس أو حمص أو فاصوليا مطبوخة (100 غ)": {"cal": 115, "pro": 8.0},
    "حليب أو لبن رائب (250 مل)": {"cal": 135, "pro": 8.5},
    "قطعة خبز عادي صغيرة (45 غ)": {"cal": 120, "pro": 3.5},
    "بطاطا مسلوقة أو مشوية (100 غ)": {"cal": 85, "pro": 2.0},
    "خضار / سلطة مشكلة (150 غ)": {"cal": 45, "pro": 2.0},
    "علبة تونة صغيرة مصفاة (حوالي 80-90 غ)": {"cal": 110, "pro": 20.0},
}


def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "targets": {"calories": 1800, "protein": 120, "water_glasses": 8},
        "workouts": [],
        "meals": [],
        "checkins": [],
    }


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def analyze_meal_image_with_gemini(image_bytes, mime_type, api_key, note=""):
    """تحليل صورة الوجبة عبر Gemini API إذا أدخل المستخدم مفتاحاً."""
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        prompt = (
            "أنت مساعد تغذية رياضي. حلل صورة الوجبة بدقة عملية، وقدّر: "
            "1) اسم الطبق والمكونات الظاهرة، 2) تقدير السعرات الحرارية الإجمالية، "
            "3) تقدير البروتين بالغرام، 4) تنبيه سريع للزيوت أو النشويات المخفية. "
            "أجب بالعربية بشكل مختصر وواضح."
        )
        if note:
            prompt += f"\nملاحظة إضافية من المستخدم: {note}"

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                prompt,
            ],
        )
        return response.text
    except Exception as e:
        return f"تعذر تحليل الصورة تلقائياً: {e}"


data = load_data()
today_str = str(date.today())

st.title("💪 تطبيق المتابعة الرياضية والغذائية")
st.caption("جدول Upper / Lower • تتبع الأوزان • السعرات والبروتين • متابعة التقدم")

with st.sidebar:
    st.header("🎯 أهدافك اليومية")
    cal_target = st.number_input(
        "سقف السعرات اليومي",
        min_value=1200,
        max_value=4500,
        value=int(data["targets"]["calories"]),
        step=50,
    )
    pro_target = st.number_input(
        "هدف البروتين اليومي (غ)",
        min_value=40,
        max_value=300,
        value=int(data["targets"]["protein"]),
        step=5,
    )
    water_target = st.number_input(
        "أكواب الماء اليومية",
        min_value=4,
        max_value=20,
        value=int(data["targets"]["water_glasses"]),
        step=1,
    )
    if st.button("💾 حفظ الأهداف", use_container_width=True):
        data["targets"] = {
            "calories": int(cal_target),
            "protein": int(pro_target),
            "water_glasses": int(water_target),
        }
        save_data(data)
        st.success("تم حفظ الأهداف!")

today_meals = [m for m in data["meals"] if m["date"] == today_str]
total_cal = sum(m["calories"] for m in today_meals)
total_pro = sum(m["protein"] for m in today_meals)

today_checkins = [c for c in data["checkins"] if c["date"] == today_str]
water_today = today_checkins[-1]["water"] if today_checkins else 0

tab1, tab2, tab3, tab4 = st.tabs(
    ["📊 الملخص اليومي", "🏋️ جدول Upper/Lower", "🍽️ الأكل والصور", "📏 القياسات"]
)

with tab1:
    st.subheader(f"ملخص اليوم ({today_str})")
    c1, c2 = st.columns(2)
    c1.metric("السعرات اليوم", f"{total_cal} / {cal_target}", delta=f"{cal_target - total_cal} متبقية")
    c2.metric("البروتين اليوم", f"{total_pro:.1f} / {pro_target} غ", delta=f"{total_pro - pro_target:.1f} غ")

    st.progress(min(total_cal / max(cal_target, 1), 1.0), text="نسبة استهلاك السعرات")
    st.progress(min(total_pro / max(pro_target, 1), 1.0), text="نسبة تحقيق البروتين")

    if total_cal > cal_target:
        st.warning("تجاوزت سقف السعرات اليومي؛ حاول تقليل الزيوت والنشويات في باقي اليوم.")
    elif total_pro < pro_target * 0.6 and len(today_meals) >= 2:
        st.info("البروتين لا يزال منخفضاً نسبياً؛ أضف بيضاً أو لبناً أو عدساً/دجاجاً في وجبتك القادمة.")

    st.markdown("---")
    st.markdown("### 💧 الماء اليوم")
    new_water = st.slider("عدد أكواب الماء اليوم", 0, 16, value=int(water_today))
    if st.button("تحديث شرب الماء"):
        data["checkins"].append(
            {
                "date": today_str,
                "water": int(new_water),
                "weight": today_checkins[-1]["weight"] if today_checkins else None,
                "waist": today_checkins[-1]["waist"] if today_checkins else None,
            }
        )
        save_data(data)
        st.success("تم تحديث الماء!")

    if today_meals:
        st.markdown("### 🧾 وجبات اليوم")
        st.dataframe(pd.DataFrame(today_meals)[["name", "calories", "protein"]], use_container_width=True)

with tab2:
    st.subheader("📅 الجدول الأسبوعي (Upper / Lower)")
    schedule_rows = [
        {"اليوم": day, "النوع": info["type"], "التركيز": info["focus"]}
        for day, info in DEFAULT_SCHEDULE.items()
    ]
    st.dataframe(pd.DataFrame(schedule_rows), use_container_width=True, hide_index=True)

    st.markdown("---")
    st.subheader("➕ تسجيل حصة تمرين وزيادة الأوزان")
    with st.form("workout_form"):
        session_type = st.selectbox("نوع الحصة", ["Upper", "Lower"])
        exercise = st.text_input("اسم التمرين (مثال: ضغط صدر بالبار، سحب علوي، سكوات)")
        col_w, col_s, col_r = st.columns(3)
        weight = col_w.number_input("الوزن (كغ)", min_value=0.0, max_value=400.0, step=2.5)
        sets = col_s.number_input("المجموعات", min_value=1, max_value=10, value=3)
        reps = col_r.text_input("التكرارات (مثال: 8-10 أو 12)", value="8-10")
        submitted_w = st.form_submit_button("حفظ التمرين")

        if submitted_w and exercise.strip():
            data["workouts"].append(
                {
                    "date": today_str,
                    "session": session_type,
                    "exercise": exercise.strip(),
                    "weight": float(weight),
                    "sets": int(sets),
                    "reps": reps.strip(),
                }
            )
            save_data(data)
            st.success("تم تسجيل التمرين!")

    if data["workouts"]:
        st.markdown("### 📈 سجل التمارين والأوزان")
        df_w = pd.DataFrame(data["workouts"])
        st.dataframe(df_w.iloc[::-1], use_container_width=True, hide_index=True)

with tab3:
    st.subheader("🍽️ إضافة وجبة من قاعدة الأطعمة الاقتصادية")
    with st.form("meal_form"):
        food_choice = st.selectbox("اختر الصنف", list(FOOD_DB.keys()))
        quantity = st.number_input("الكمية / عدد الوحدات أو الحصص (100 غ أو قطعة/ملعقة)", min_value=0.25, max_value=20.0, value=1.0, step=0.25)
        custom_note = st.text_input("اسم مخصص أو ملاحظة (اختياري)")
        submitted_m = st.form_submit_button("إضافة الوجبة")

        if submitted_m:
            base = FOOD_DB[food_choice]
            cal_val = round(base["cal"] * quantity, 1)
            pro_val = round(base["pro"] * quantity, 1)
            label = custom_note.strip() if custom_note.strip() else f"{food_choice} × {quantity}"
            data["meals"].append(
                {
                    "date": today_str,
                    "name": label,
                    "calories": cal_val,
                    "protein": pro_val,
                }
            )
            save_data(data)
            st.success(f"تمت إضافة: {cal_val} سعرة و {pro_val} غ بروتين")

    st.markdown("---")
    st.subheader("📷 تصوير / رفع صورة الوجبة لتقدير السعرات والبروتين")
    uploaded_img = st.file_uploader("اختر أو التقط صورة للوجبة", type=["jpg", "jpeg", "png", "webp"])
    img_note = st.text_input("أضف توضيحاً سريعاً إن أردت (مثال: حساء عدس مع ملعقة زيت وبيضة)")
    gemini_key = st.text_input("مفتاح Gemini API (اختياري للتحليل البصري التلقائي)", type="password")

    if uploaded_img is not None:
        st.image(uploaded_img, caption="صورة الوجبة", use_container_width=True)
        if st.button("🔍 تحليل الصورة الآن"):
            if not gemini_key.strip():
                st.info(
                    "أدخل مفتاح Gemini API لتحليل الصورة تلقائياً، أو استخدم حاسبة الأطعمة بالأعلى لتسجيل السعرات والبروتين مباشرة."
                )
            else:
                with st.spinner("جاري تحليل الوجبة..."):
                    analysis = analyze_meal_image_with_gemini(
                        uploaded_img.getvalue(),
                        uploaded_img.type or "image/jpeg",
                        gemini_key.strip(),
                        img_note,
                    )
                st.markdown(analysis)

with tab4:
    st.subheader("📏 متابعة الوزن ومحيط الخصر")
    with st.form("checkin_form"):
        c_w, c_ws = st.columns(2)
        w_val = c_w.number_input("الوزن الحالي (كغ)", min_value=35.0, max_value=250.0, value=80.0, step=0.1)
        ws_val = c_ws.number_input("محيط الخصر (سم — اختياري)", min_value=0.0, max_value=200.0, value=0.0, step=0.5)
        submitted_c = st.form_submit_button("حفظ القياس")

        if submitted_c:
            data["checkins"].append(
                {
                    "date": today_str,
                    "water": int(water_today),
                    "weight": float(w_val),
                    "waist": float(ws_val) if ws_val > 0 else None,
                }
            )
            save_data(data)
            st.success("تم حفظ القياس!")

    if data["checkins"]:
        df_c = pd.DataFrame(data["checkins"])
        st.dataframe(df_c.iloc[::-1], use_container_width=True, hide_index=True)
