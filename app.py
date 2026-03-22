import os
import sqlite3
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)
app.secret_key = os.environ.get('APP_SECRET_KEY', 'dev-secret-key')

DB_PATH = os.path.join(os.path.dirname(__file__), 'data.db')

HEX_SIZES = [
    {"inch": "5/64", "decimal_inch": 0.0781, "mm": 2.0},
    {"inch": "3/32", "decimal_inch": 0.0938, "mm": 2.5},
    {"inch": "7/64", "decimal_inch": 0.1094, "mm": 2.778},
    {"inch": "1/8",  "decimal_inch": 0.125,  "mm": 3.175},
    {"inch": "9/64", "decimal_inch": 0.1406, "mm": 3.571},
    {"inch": "5/32", "decimal_inch": 0.1563, "mm": 3.969},
    {"inch": "3/16", "decimal_inch": 0.1875, "mm": 4.763},
    {"inch": "7/32", "decimal_inch": 0.2188, "mm": 5.556},
    {"inch": "1/4",  "decimal_inch": 0.25,   "mm": 6.35},
    {"inch": "5/16", "decimal_inch": 0.3125, "mm": 7.938},
    {"inch": "3/8",  "decimal_inch": 0.375,  "mm": 9.525},
    {"inch": "7/16", "decimal_inch": 0.4375, "mm": 11.113},
    {"inch": "1/2",  "decimal_inch": 0.5,    "mm": 12.7},
]

METRIC_SIZES = [1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 10.0, 12.0]

COMMON_BIKE_USES = {
    2.0:  "Brake/derailleur cable pinch bolts",
    2.5:  "Brake pad fixing bolts, small accessory bolts",
    3.0:  "Water bottle cage bolts, some derailleur limit screws",
    4.0:  "Stem faceplate bolts, brake caliper bolts",
    5.0:  "Stem bolts, handlebar clamp bolts, bottle cages",
    6.0:  "Crank arm bolts (some), stem steerer clamp",
    7.0:  "Some headset bolts",
    8.0:  "Crank bolts, pedal spindle flats",
    10.0: "Large crank bolts, bottom bracket",
    12.0: "Bottom bracket cups (some)",
}


def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS conversions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        input_value REAL,
        input_unit TEXT,
        result_mm REAL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    conn.commit()
    conn.close()


def log_conversion(input_value, input_unit, result_mm):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('INSERT INTO conversions (input_value, input_unit, result_mm) VALUES (?, ?, ?)',
              (input_value, input_unit, result_mm))
    conn.commit()
    conn.close()


@app.route('/')
def index():
    return render_template(
        'index.html',
        metric_sizes=METRIC_SIZES,
        hex_sizes=HEX_SIZES,
        bike_uses=COMMON_BIKE_USES,
        paddle_sandbox=os.environ.get('PADDLE_SANDBOX', 'true').lower() == 'true',
        paddle_price_id=os.environ.get('PADDLE_PRICE_ID', ''),
        paddle_client_token=os.environ.get('PADDLE_CLIENT_TOKEN', ''),
    )


@app.route('/convert', methods=['POST'])
def convert():
    data = request.get_json()
    value = data.get('value')
    unit = data.get('unit', 'inch')

    try:
        value = float(value)
    except (TypeError, ValueError):
        return jsonify({'error': 'Invalid value'}), 400

    if unit == 'inch':
        result_mm = round(value * 25.4, 3)
    elif unit == 'mm':
        result_mm = value
    else:
        return jsonify({'error': 'Invalid unit'}), 400

    log_conversion(value, unit, result_mm)

    bike_use = COMMON_BIKE_USES.get(result_mm, None)
    if not bike_use:
        closest = min(COMMON_BIKE_USES.keys(), key=lambda x: abs(x - result_mm))
        if abs(closest - result_mm) < 0.5:
            bike_use = COMMON_BIKE_USES[closest]

    return jsonify({'mm': result_mm, 'inch': round(result_mm / 25.4, 4), 'bike_use': bike_use})


@app.route('/success')
def success():
    return render_template('success.html')


@app.route('/cancel')
def cancel():
    return render_template('cancel.html')


@app.route('/health')
def health():
    return jsonify({'status': 'ok'}), 200


init_db()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
