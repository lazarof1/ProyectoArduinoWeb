import serial
import sqlite3
import time
from flask import Flask, render_template, jsonify
import threading

# --- CONFIGURACIÓN ---
SERIAL_PORT = 'COM5'  
BAUD_RATE = 9600
DATABASE_FILE = 'sensor_data.db'

# --- INICIALIZACIÓN DE LA BASE DE DATOS ---
def init_db():
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            temperature REAL,
            humidity REAL
        )
    ''')
    conn.commit()
    conn.close()

# --- FUNCIÓN PARA LEER DEL ARDUINO Y GUARDAR DATOS ---
def read_from_arduino():
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        time.sleep(2)
        print(f"Escuchando en el puerto {SERIAL_PORT}...")
    except serial.SerialException:
        print(f"Error: No se pudo abrir el puerto {SERIAL_PORT}. ¿Es el correcto? ¿Está cerrado en el IDE de Arduino?")
        return

    conn = sqlite3.connect(DATABASE_FILE, check_same_thread=False)
    cursor = conn.cursor()
    while True:
        if ser.in_waiting > 0:
            try:
                line = ser.readline().decode('utf-8').strip()
                if line:
                    print(f"Dato recibido: {line}")
                    temp_str, hum_str = line.split(',')
                    temp = float(temp_str)
                    hum = float(hum_str)
                    cursor.execute("INSERT INTO readings (temperature, humidity) VALUES (?, ?)", (temp, hum))
                    conn.commit()
            except Exception as e:
                print(f"Dato inválido o error: {e}")
        time.sleep(1)

# --- APLICACIÓN WEB ---
app = Flask("mi_app_de_sensor")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/data')
def get_data():
    conn = sqlite3.connect(DATABASE_FILE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    # Devuelve las últimas 30 lecturas
    cursor.execute("SELECT timestamp, temperature, humidity FROM readings ORDER BY id DESC LIMIT 30")
    rows = cursor.fetchall()
    conn.close()
    return jsonify([dict(row) for row in reversed(rows)])


init_db()
arduino_thread = threading.Thread(target=read_from_arduino, daemon=True)
arduino_thread.start()

# -- con esto logramos que no solo se escuche a si mismo si no que  incluye las direcciones IPv6--
app.run(host='0.0.0.0', debug=True, use_reloader=False)