from flask import Flask, request, jsonify, render_template
import sqlite3
from datetime import datetime
import pandas as pd
import pickle
import os

app = Flask(__name__)

# ==========================================
# 🧠 PHASE 1: WAKE UP THE COLAB AI BRAIN
# ==========================================
try:
    # This looks for the file you downloaded from Google Colab
    ai_model = pickle.load(open('optimeal_brain.pkl', 'rb'))
    print("\n✅ [SUCCESS] OptiMeal AI Brain loaded successfully!")
except Exception as e:
    print(f"\n⚠️ [WARNING] AI Brain offline or not found! Reason: {e}")
    ai_model = None


# ==========================================
# 🗄️ PHASE 2: DATABASE SETUP
# ==========================================
def init_db():
    with sqlite3.connect("local_optimeal.db") as conn:
        cursor = conn.cursor()
        # Creates the table if it doesn't exist yet
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS Responses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                Date TEXT,
                Meal_Type TEXT,
                Item_1 INTEGER,
                Item_2 INTEGER,
                Item_3 INTEGER
            )
        ''')
        conn.commit()

init_db()


# ==========================================
# 🌐 PHASE 3: WEB ROUTES & MENUS
# ==========================================
# Dictionary holding the daily menu
MENUS = {
    "breakfast": ["Idly", "Upma", "Kichadi"],
    "lunch": ["Rice", "Meals", "Gravy"],
    "dinner": ["Chapathi", "Noodles", "Paneer"]
}

@app.route('/')
def index():
    # Serves your Student Mobile App
    return render_template('index.html')

@app.route('/admin')
def admin():
    # Serves your Warden Dashboard
    return render_template('admin.html')

@app.route('/get_menu/<meal_type>', methods=['GET'])
def get_menu(meal_type):
    # Sends the correct menu items to the frontend checkboxes
    items = MENUS.get(meal_type, ["Not Set", "Not Set", "Not Set"])
    return jsonify({"items": items})

@app.route('/update_menu', methods=['POST'])
def update_menu():
    # 1. Catch the data sent by the Warden Dashboard's Publish button
    data = request.json
    meal_type = data.get('meal')
    
    # 2. Extract the 3 new dishes (fallback to "Not Set" if empty)
    new_item_1 = data.get('item1', 'Not Set')
    new_item_2 = data.get('item2', 'Not Set')
    new_item_3 = data.get('item3', 'Not Set')

    # 3. Overwrite the global MENUS dictionary in Python
    if meal_type in MENUS:
        MENUS[meal_type] = [new_item_1, new_item_2, new_item_3]
        print(f"✅ Menu Updated for {meal_type.upper()}: {MENUS[meal_type]}")
        return jsonify({"status": "success"})
    else:
        return jsonify({"status": "error", "message": "Invalid meal type"}), 400

@app.route('/submit_plate', methods=['POST'])
def submit_plate():
    # Captures the student's vote and saves it to the SQLite database
    data = request.json
    meal_type = data.get('meal')
    i1 = data.get('i1', 0)
    i2 = data.get('i2', 0)
    i3 = data.get('i3', 0)
    today = datetime.now().strftime('%Y-%m-%d')

    with sqlite3.connect("local_optimeal.db") as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO Responses (Date, Meal_Type, Item_1, Item_2, Item_3)
            VALUES (?, ?, ?, ?, ?)
        ''', (today, meal_type, i1, i2, i3))
        conn.commit()
        
    return jsonify({"status": "success"})


# ==========================================
# 🤖 PHASE 4: THE AI PREDICTION ENGINE
# ==========================================
@app.route('/get_counts/<meal_type>', methods=['GET'])
def get_counts(meal_type):
    today = datetime.now().strftime('%Y-%m-%d')
    
    with sqlite3.connect("local_optimeal.db") as conn:
        cursor = conn.cursor()
        # Count the specific items AND the total number of students
        cursor.execute("SELECT SUM(Item_1), SUM(Item_2), SUM(Item_3), COUNT(*) FROM Responses WHERE Date = ? AND Meal_Type = ?", (today, meal_type))
        row = cursor.fetchone()

        counts = [row[0] or 0, row[1] or 0, row[2] or 0] if row else [0, 0, 0]
        total_confirms = row[3] if row else 0

    # --- THE DEBUG RADAR & AI LOGIC ---
    ai_prediction = 0
    if ai_model and total_confirms > 0:
        try:
            # We format the data exactly how your Colab model expects it (Pandas DataFrame)
            input_data = pd.DataFrame({'App_Confirms': [total_confirms]})
            
            # Ask the AI to predict!
            ai_prediction = int(ai_model.predict(input_data)[0])
            
            # IF IT WORKS, IT PRINTS THIS:
            print(f"🤖 [AI SUCCESS] {total_confirms} Confirms -> AI Predicts {ai_prediction} Total Plates.")
            
        except Exception as e:
            # IF IT FAILS, IT PRINTS THE ERROR AND USES SAFETY MATH:
            print(f"❌ [AI CRASHED] Reason: {e}")
            ai_prediction = total_confirms + int(total_confirms * 0.10)
            
    elif total_confirms == 0:
        ai_prediction = 0

    return jsonify({
        "counts": counts,
        "total_confirms": total_confirms,
        "ai_prediction": ai_prediction
    })


# ==========================================
# 🚀 SERVER STARTUP
# ==========================================
if __name__ == '__main__':
    # Runs the server on your local Wi-Fi network
    app.run(host='0.0.0.0', port=5000, debug=True)