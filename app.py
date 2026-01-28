from flask import Flask, render_template, send_from_directory, request, jsonify
import sqlite3, json, os
from datetime import datetime, date
import smtplib
from email.message import EmailMessage
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
UPLOAD_FOLDER = "uploads"

# ---------- DATABASE ----------
def db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

# ---------- AGE CALCULATION ----------
def calculate_age(dob_str):
    dob = datetime.strptime(dob_str, "%Y-%m-%d").date()
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

# ---------- SERVE UPLOADS ----------
@app.route('/uploads/<path:filename>')
def uploaded_files(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

# ---------- HOME PAGE ----------
@app.route("/")
def home():

    # ---------- HERO JSON ----------
    try:
        with open("hero.json", "r", encoding="utf-8") as f:
            hero = json.load(f)
    except:
        hero = {}

    # ---------- ABOUT JSON ----------
    try:
        with open("about.json", "r", encoding="utf-8") as f:
            about = json.load(f)
            about["age"] = calculate_age(about["dob"])
            about["description"] = about["description"].replace("\n", "<br>")
    except:
        about = {}

    con = db()
    cur = con.cursor()

    # ---------- LOGO ----------
    cur.execute("SELECT image FROM logo WHERE id = 1")
    logo_row = cur.fetchone()
    logo = logo_row["image"] if logo_row else None

    # ---------- PHOTOGRAPHER PHOTO ----------
    cur.execute("SELECT image FROM photographer WHERE id = 1")
    photographer_row = cur.fetchone()
    photographer_photo = photographer_row["image"] if photographer_row else None

    # ---------- HERO PHOTOS ----------
    cur.execute("SELECT image FROM wedding")
    hero_photos = cur.fetchall()

    # ---------- PORTFOLIO ----------
    cur.execute("""
        SELECT shooting_type, image, description
        FROM portfolio
        ORDER BY shooting_type, id
    """)
    rows = cur.fetchall()

    portfolio = {}
    for r in rows:
        stype = r["shooting_type"]
        if stype not in portfolio:
            portfolio[stype] = {
                "description": r["description"],
                "images": []
            }
        portfolio[stype]["images"].append(r["image"])

    # ---------- POSTS (from first code) ----------
    cur.execute("""
        SELECT id, shooting_type, image, description, created_at
        FROM post
        ORDER BY datetime(created_at) DESC
    """)
    posts_raw = cur.fetchall()

    # Grouping logic
    grouped_posts = []
    used = set()
    for i, p in enumerate(posts_raw):
        if p['id'] in used:
            continue
        group = [p]
        used.add(p['id'])
        t1 = datetime.strptime(p['created_at'], "%Y-%m-%d %H:%M:%S")
        for j in range(i+1, len(posts_raw)):
            q = posts_raw[j]
            if q['id'] in used:
                continue
            t2 = datetime.strptime(q['created_at'], "%Y-%m-%d %H:%M:%S")
            diff = abs((t1 - t2).total_seconds()) / 60
            if q['shooting_type'] == p['shooting_type'] and q['description'] == p['description'] and diff <= 10:
                group.append(q)
                used.add(q['id'])
        grouped_posts.append({
            'shooting_type': p['shooting_type'],
            'description': p['description'],
            'group': group
        })

    shooting_types = sorted(list({p['shooting_type'] for p in posts_raw}))

    # ---------- CONTACT SECTION ----------
    cur.execute("SELECT * FROM Contact ORDER BY id")
    contacts = cur.fetchall()

    cur.execute("SELECT platform_name, logo_path FROM AppLogo")
    logos_rows = cur.fetchall()
    logo_dict = {row["platform_name"]: row["logo_path"] for row in logos_rows}

    contact_list = []
    for row in contacts:
        contact_list.append({
            "platformname": row["platformname"],
            "details": row["details"],
            "link": row["link"],
            "logo": logo_dict.get(row["platformname"])
        })

    con.close()

    return render_template(
        "index.html",
        hero=hero,
        photos=hero_photos,
        portfolio=portfolio,
        about=about,
        logo=logo,
        photographer_photo=photographer_photo,
        contacts=contact_list,
        grouped_posts=grouped_posts,       # <-- added posts
        shooting_types=shooting_types      # <-- added shooting types
    )

# ---------- SUPPORT MAIL (SMTP) ----------
@app.route("/send-support", methods=["POST"])
def send_support():
    subject = request.form.get("subject")
    problem = request.form.get("problem")

    if not subject or not problem:
        return jsonify({"status": "error"})

    try:
        with open("support_mail.json", "r", encoding="utf-8") as f:
            cfg = json.load(f)

        msg = EmailMessage()
        msg["From"] = cfg["sender_email"]
        msg["To"] = cfg["receiver_email"]
        msg["Subject"] = f"Support Request: {subject}"

        msg.set_content(f"""
New Support Request

Subject:
{subject}

Problem:
{problem}
        """)

        with smtplib.SMTP(cfg["smtp_server"], cfg["smtp_port"]) as server:
            server.starttls()
            server.login(cfg["sender_email"], cfg["app_password"])
            server.send_message(msg)

        return jsonify({"status": "success"})

    except Exception as e:
        print("Support Mail Error:", e)
        return jsonify({"status": "error"})


# ---------- ADMIN LOGIN ----------
@app.route("/admin-login", methods=["POST"])
def admin_login():
    data = request.get_json()
    user_id = data.get("userid")
    password = data.get("password")

    # Change these credentials as needed
    ADMIN_ID = "admin"
    ADMIN_PASS = "1234"

    if user_id == ADMIN_ID and password == ADMIN_PASS:
        return jsonify({"status": "success"})
    else:
        return jsonify({"status": "error"})

@app.route("/admin")
def admin_page():
    try:
        with open("hero.json", "r", encoding="utf-8") as f:
            hero = json.load(f)
    except:
        hero = {}

    # ---------- ABOUT JSON ----------
    try:
        with open("about.json", "r", encoding="utf-8") as f:
            about = json.load(f)
            about["age"] = calculate_age(about["dob"])
            about["description"] = about["description"].replace("\n", "<br>")
    except:
        about = {}

    con = db()
    cur = con.cursor()

    # ---------- LOGO ----------
    cur.execute("SELECT image FROM logo WHERE id = 1")
    logo_row = cur.fetchone()
    logo = logo_row["image"] if logo_row else None

    # ---------- PHOTOGRAPHER PHOTO ----------
    cur.execute("SELECT image FROM photographer WHERE id = 1")
    photographer_row = cur.fetchone()
    photographer_photo = photographer_row["image"] if photographer_row else None

    # ---------- HERO PHOTOS ----------
    cur.execute("SELECT image FROM wedding")
    hero_photos = cur.fetchall()

    # ---------- PORTFOLIO ----------
    cur.execute("""
        SELECT shooting_type, image, description
        FROM portfolio
        ORDER BY shooting_type, id
    """)
    rows = cur.fetchall()

    portfolio = {}
    for r in rows:
        stype = r["shooting_type"]
        img = r["image"]

        # Skip rows where image is None or empty
        if not img:
            continue

        if stype not in portfolio:
            portfolio[stype] = {
                "description": r["description"],
                "images": []
            }
        portfolio[stype]["images"].append(img)


    # ---------- POSTS (from first code) ----------
    cur.execute("""
        SELECT id, shooting_type, image, description, created_at
        FROM post
        ORDER BY datetime(created_at) DESC
    """)
    posts_raw = cur.fetchall()

    # Grouping logic
    grouped_posts = []
    used = set()
    for i, p in enumerate(posts_raw):
        if p['id'] in used:
            continue
        group = [p]
        used.add(p['id'])
        t1 = datetime.strptime(p['created_at'], "%Y-%m-%d %H:%M:%S")
        for j in range(i+1, len(posts_raw)):
            q = posts_raw[j]
            if q['id'] in used:
                continue
            t2 = datetime.strptime(q['created_at'], "%Y-%m-%d %H:%M:%S")
            diff = abs((t1 - t2).total_seconds()) / 60
            if q['shooting_type'] == p['shooting_type'] and q['description'] == p['description'] and diff <= 10:
                group.append(q)
                used.add(q['id'])
        grouped_posts.append({
            'shooting_type': p['shooting_type'],
            'description': p['description'],
            'group': group
        })

    shooting_types = sorted(list({p['shooting_type'] for p in posts_raw}))

    # ---------- CONTACT SECTION ----------
    cur.execute("SELECT * FROM Contact ORDER BY id")
    contacts = cur.fetchall()

    cur.execute("SELECT platform_name, logo_path FROM AppLogo")
    logos_rows = cur.fetchall()
    logo_dict = {row["platform_name"]: row["logo_path"] for row in logos_rows}

    contact_list = []
    for row in contacts:
        contact_list.append({
            "platformname": row["platformname"],
            "details": row["details"],
            "link": row["link"],
            "logo": logo_dict.get(row["platformname"])
        })

    con.close()

    return render_template(
        "admin.html",
        hero=hero,
        photos=hero_photos,
        portfolio=portfolio,
        about=about,
        logo=logo,
        photographer_photo=photographer_photo,
        contacts=contact_list,
        grouped_posts=grouped_posts,       # <-- added posts
        shooting_types=shooting_types      # <-- added shooting types
    )

@app.route("/upload-logo", methods=["POST"])
def upload_logo():
    if "logo" not in request.files:
        return jsonify({"status": "error", "message": "No file part"})

    file = request.files["logo"]
    if file.filename == "":
        return jsonify({"status": "error", "message": "No selected file"})

    filename = secure_filename(file.filename)
    filepath = os.path.join(UPLOAD_FOLDER, filename)

    con = db()
    cur = con.cursor()

    # Get old logo
    cur.execute("SELECT image FROM logo WHERE id = 1")
    old_logo = cur.fetchone()
    if old_logo:
        old_path = os.path.join(UPLOAD_FOLDER, old_logo["image"])
        if os.path.exists(old_path):
            os.remove(old_path)

    # Save new logo
    file.save(filepath)

    # Update database
    cur.execute("UPDATE logo SET image = ? WHERE id = 1", (filename,))
    con.commit()
    con.close()

    return jsonify({"status": "success", "message": "Logo updated successfully"})

WEDDING_FOLDER = os.path.join(UPLOAD_FOLDER, "wedding")
os.makedirs(WEDDING_FOLDER, exist_ok=True)

@app.route("/admin/hero-photos")
def admin_hero_photos():
    con = db()
    cur = con.cursor()
    cur.execute("SELECT id, image FROM wedding ORDER BY id ASC LIMIT 10")
    photos = [dict(row) for row in cur.fetchall()]
    con.close()
    return jsonify(photos)

@app.route("/admin/replace-hero-photo/<int:photo_id>", methods=["POST"])
def replace_hero_photo(photo_id):
    file = request.files.get("photo")
    if not file:
        return jsonify({"status": "error", "message": "No file uploaded"})

    con = db()
    cur = con.cursor()

    cur.execute("SELECT image FROM wedding WHERE id=?", (photo_id,))
    row = cur.fetchone()

    if not row:
        con.close()
        return jsonify({"status": "error", "message": "Photo not found"})

    old_image_path = row["image"]
    old_full_path = os.path.join(UPLOAD_FOLDER, old_image_path)

    # Delete old file
    if os.path.exists(old_full_path):
        os.remove(old_full_path)

    # Save new file
    new_filename = f"wedding_{photo_id}_{int(datetime.now().timestamp())}.jpg"
    new_full_path = os.path.join(WEDDING_FOLDER, new_filename)
    file.save(new_full_path)

    new_db_path = f"wedding/{new_filename}"

    cur.execute("UPDATE wedding SET image=? WHERE id=?", (new_db_path, photo_id))
    con.commit()
    con.close()

    return jsonify({"status": "success", "new_path": new_db_path})

@app.route("/admin/get-hero-details")
def get_hero_details():
    try:
        with open("hero.json", "r", encoding="utf-8") as f:
            data = json.load(f)
        return jsonify({"status": "success", "data": data})
    except:
        return jsonify({"status": "error"})
@app.route("/admin/update-hero-details", methods=["POST"])
def update_hero_details():
    try:
        data = request.get_json()

        hero_data = {
            "title": data.get("title", ""),
            "slogan": data.get("slogan", ""),
            "address_text": data.get("address_text", ""),
            "address_link": data.get("address_link", "")
        }

        # Read existing file (safety)
        if os.path.exists("hero.json"):
            with open("hero.json", "r", encoding="utf-8") as f:
                existing = json.load(f)
        else:
            existing = {}

        existing.update(hero_data)

        # Write back to JSON
        with open("hero.json", "w", encoding="utf-8") as f:
            json.dump(existing, f, indent=4)

        return jsonify({"status": "success"})

    except Exception as e:
        print("Hero Update Error:", e)
        return jsonify({"status": "error"})

@app.route("/admin/portfolio/types")
def get_portfolio_types():
    con = db()
    cur = con.cursor()
    cur.execute("SELECT DISTINCT shooting_type FROM portfolio ORDER BY shooting_type")
    types = [row["shooting_type"] for row in cur.fetchall()]
    con.close()
    return jsonify(types)

@app.route("/admin/portfolio/<shooting_type>")
def get_portfolio_by_type(shooting_type):
    con = db()
    cur = con.cursor()

    cur.execute("""
        SELECT id, image FROM portfolio
        WHERE shooting_type = ?
        ORDER BY id
        LIMIT 10
    """, (shooting_type,))
    images = cur.fetchall()

    cur.execute("""
        SELECT description FROM portfolio
        WHERE shooting_type = ?
        LIMIT 1
    """, (shooting_type,))
    desc_row = cur.fetchone()

    con.close()

    return jsonify({
        "images": [{"id": r["id"], "image": r["image"]} for r in images],
        "description": desc_row["description"] if desc_row else ""
    })

@app.route("/admin/portfolio/save", methods=["POST"])
def save_portfolio_changes():
    shooting_type = request.form.get("shooting_type")
    description = request.form.get("description")
    removed_ids = request.form.getlist("removed_ids[]")
    changed_files = request.files

    con = db()
    cur = con.cursor()

    # 🔹 UPDATE DESCRIPTION FOR ALL ROWS OF THIS TYPE
    cur.execute(
        "UPDATE portfolio SET description=? WHERE shooting_type=?",
        (description, shooting_type)
    )

    # 🔹 REMOVE IMAGES (Soft Delete + File Delete)
    for pid in removed_ids:
        cur.execute("SELECT image FROM portfolio WHERE id=?", (pid,))
        row = cur.fetchone()

        if row and row["image"]:
            # Convert DB web path → OS path
            old_file_path = os.path.join(UPLOAD_FOLDER, row["image"].replace("/", os.sep))
            if os.path.exists(old_file_path):
                os.remove(old_file_path)

        cur.execute("UPDATE portfolio SET image=NULL WHERE id=?", (pid,))

    # 🔹 CHANGE / REPLACE IMAGES
    for key in changed_files:
        if key.startswith("change_"):
            pid = key.split("_")[1]
            file = changed_files[key]

            # --- Delete old file first ---
            cur.execute("SELECT image FROM portfolio WHERE id=?", (pid,))
            row = cur.fetchone()

            if row and row["image"]:
                old_file_path = os.path.join(UPLOAD_FOLDER, row["image"].replace("/", os.sep))
                if os.path.exists(old_file_path):
                    os.remove(old_file_path)

            # --- Save new file ---
            filename = f"{int(datetime.now().timestamp())}_{file.filename}"

            folder_path = os.path.join(UPLOAD_FOLDER, "portfolio", shooting_type)
            os.makedirs(folder_path, exist_ok=True)

            file_path = os.path.join(folder_path, filename)
            file.save(file_path)

            # --- Store WEB PATH (always forward slash) ---
            web_path = f"portfolio/{shooting_type}/{filename}"

            cur.execute("UPDATE portfolio SET image=? WHERE id=?", (web_path, pid))

    con.commit()
    con.close()

    return jsonify({"status": "success"})

def normalize_stype(stype):
    return stype.strip().title()   # wedding → Wedding

@app.route("/check-shooting-type", methods=["POST"])
def check_shooting_type():
    stype_raw = request.json.get("shooting_type", "")
    stype = normalize_stype(stype_raw)

    con = db()
    cur = con.cursor()

    # Case-insensitive check
    cur.execute("SELECT 1 FROM portfolio WHERE LOWER(shooting_type) = LOWER(?)", (stype,))
    exists = cur.fetchone() is not None

    con.close()
    return jsonify({"exists": exists})

from werkzeug.utils import secure_filename

@app.route("/add-portfolio", methods=["POST"])
def add_portfolio():
    stype_raw = request.form.get("shooting_type", "")
    desc = request.form.get("description", "").strip()
    photos = request.files.getlist("photos")

    if not stype_raw or not photos:
        return jsonify({"status": "error"})

    # Normalize shooting type
    stype = normalize_stype(stype_raw)

    con = db()
    cur = con.cursor()

    # 🔴 Prevent duplicate shooting types (case-insensitive)
    cur.execute("SELECT 1 FROM portfolio WHERE LOWER(shooting_type) = LOWER(?)", (stype,))
    if cur.fetchone():
        con.close()
        return jsonify({"status": "exists"})

    # 📁 Create folder using normalized name
    folder = os.path.join("uploads", "portfolio", stype)
    os.makedirs(folder, exist_ok=True)

    for photo in photos:
        filename = secure_filename(photo.filename)
        save_path = os.path.join(folder, filename)
        photo.save(save_path)

        # Save relative DB path
        db_path = f"portfolio/{stype}/{filename}"

        cur.execute(
            "INSERT INTO portfolio (shooting_type, image, description) VALUES (?, ?, ?)",
            (stype, db_path, desc)
        )

    con.commit()
    con.close()
    return jsonify({"status": "success"})

import shutil  # for deleting folders

@app.route("/delete-portfolio-shooting-type", methods=["POST"])
def delete_portfolio_shooting_type():
    data = request.get_json()
    stype = data.get("shooting_type")

    if not stype:
        return jsonify({"status": "error", "message": "Shooting type not provided"})

    con = db()
    cur = con.cursor()

    try:
        # ---------- 1. Delete all rows in DB for this shooting_type ----------
        cur.execute("DELETE FROM portfolio WHERE shooting_type = ?", (stype,))
        con.commit()

        # ---------- 2. Delete folder in uploads/portfolio/<shooting_type> ----------
        folder_path = os.path.join(UPLOAD_FOLDER, "portfolio", stype)
        if os.path.exists(folder_path):
            shutil.rmtree(folder_path)

        return jsonify({"status": "success"})

    except Exception as e:
        print("Delete Portfolio Error:", e)
        return jsonify({"status": "error", "message": str(e)})

    finally:
        con.close()

from werkzeug.utils import secure_filename
from datetime import datetime, timedelta
import os

POST_FOLDER = os.path.join(UPLOAD_FOLDER, "post")
os.makedirs(POST_FOLDER, exist_ok=True)

@app.route("/upload-post", methods=["POST"])
def upload_post():
    shooting_type = request.form.get("shooting_type")
    new_type = request.form.get("new_shooting_type")
    description = request.form.get("description")
    files = request.files.getlist("media")

    if shooting_type == "Other" and new_type:
        shooting_type = new_type.strip()

    if not shooting_type or not description or not files:
        return jsonify({"status": "error", "message": "Missing data"})

    con = db()
    cur = con.cursor()
    now = datetime.now()
    now_str = now.strftime("%Y-%m-%d %H:%M:%S")

    # --- GROUP ID LOGIC ---
    ten_minutes_ago = (now - timedelta(minutes=10)).strftime("%Y-%m-%d %H:%M:%S")

    # Check for existing group
    cur.execute("""
        SELECT group_id FROM post
        WHERE shooting_type=? AND description=? AND created_at >= ?
        ORDER BY created_at DESC LIMIT 1
    """, (shooting_type, description, ten_minutes_ago))
    row = cur.fetchone()

    if row and row["group_id"]:  # Existing group found
        group_id = row["group_id"]
    else:  # New group → generate numeric ID
        cur.execute("SELECT MAX(group_id) as max_id FROM post")
        max_row = cur.fetchone()
        group_id = (max_row["max_id"] + 1) if max_row and max_row["max_id"] else 1

    # --- SAVE FILES ---
    for file in files[:10]:  # Max 10 files
        if file.filename == "":
            continue
        filename = secure_filename(file.filename)
        save_path = os.path.join(POST_FOLDER, filename)
        file.save(save_path)

        db_path = f"post/{filename}"

        cur.execute("""
            INSERT INTO post (shooting_type, image, description, created_at, group_id)
            VALUES (?, ?, ?, ?, ?)
        """, (shooting_type, db_path, description, now_str, group_id))

    con.commit()
    con.close()

    return jsonify({"status": "success"})


# ---------- RUN ----------
if __name__ == "__main__":
    app.run(debug=True)
