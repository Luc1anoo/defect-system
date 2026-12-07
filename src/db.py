from pathlib import Path
import sqlite3
from contextlib import contextmanager
ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "defects.db"
SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS substrates (
 substrate_id TEXT PRIMARY KEY, lot_id TEXT NOT NULL, site TEXT NOT NULL,
 substrate_type TEXT NOT NULL, shape TEXT NOT NULL, size_inch REAL NOT NULL,
 area_cm2 REAL NOT NULL, process_flow TEXT NOT NULL, process_step TEXT NOT NULL,
 process_equipment TEXT NOT NULL, equipment_type TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS inspection_records (
 inspection_id TEXT PRIMARY KEY, substrate_id TEXT NOT NULL,
 inspection_equipment TEXT NOT NULL, recipe TEXT NOT NULL, inspection_time TEXT NOT NULL,
 FOREIGN KEY(substrate_id) REFERENCES substrates(substrate_id));
CREATE TABLE IF NOT EXISTS defects (
 defect_id TEXT PRIMARY KEY, inspection_id TEXT NOT NULL, original_type TEXT NOT NULL,
 x_mm REAL NOT NULL, y_mm REAL NOT NULL, length_um REAL NOT NULL,
 width_um REAL NOT NULL, area_um2 REAL NOT NULL, diameter_um REAL NOT NULL,
 severity TEXT NOT NULL, confidence REAL NOT NULL,
 original_status TEXT NOT NULL DEFAULT 'Pending Review',
 FOREIGN KEY(inspection_id) REFERENCES inspection_records(inspection_id));
CREATE TABLE IF NOT EXISTS defect_images (
 image_id INTEGER PRIMARY KEY AUTOINCREMENT, defect_id TEXT NOT NULL,
 image_path TEXT NOT NULL, image_kind TEXT NOT NULL DEFAULT 'Original',
 FOREIGN KEY(defect_id) REFERENCES defects(defect_id));
CREATE TABLE IF NOT EXISTS defect_reviews (
 review_id INTEGER PRIMARY KEY AUTOINCREMENT, defect_id TEXT NOT NULL,
 reviewed_type TEXT NOT NULL, review_status TEXT NOT NULL, reviewer TEXT NOT NULL,
 reason TEXT, reviewed_at TEXT NOT NULL, FOREIGN KEY(defect_id) REFERENCES defects(defect_id));
CREATE TABLE IF NOT EXISTS spc_specs (
 spec_id INTEGER PRIMARY KEY AUTOINCREMENT, substrate_type TEXT NOT NULL,
 size_inch REAL NOT NULL, process_step TEXT NOT NULL, metric TEXT NOT NULL,
 unit TEXT NOT NULL, lsl REAL, target REAL, usl REAL,
 effective_from TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 1,
 active INTEGER NOT NULL DEFAULT 1);
"""
@contextmanager
def connect():
    DB_PATH.parent.mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(DB_PATH)
    con.row_factory=sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        yield con
        con.commit()
    finally:
        con.close()
def init_db():
    with connect() as con: con.executescript(SCHEMA)
def query_df(sql,params=()):
    import pandas as pd
    with connect() as con: return pd.read_sql_query(sql,con,params=params)
def execute(sql,params=()):
    with connect() as con: return con.execute(sql,params).lastrowid
