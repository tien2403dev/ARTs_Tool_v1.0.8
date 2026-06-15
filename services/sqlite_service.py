
import sqlite3
import sys
import os
from pathlib import Path


def get_app_dir():
    """
    Trả về thư mục gốc của ứng dụng.

    - Khi chạy bằng Python:
        ARTs_App/

    - Khi chạy bằng EXE:
        Thư mục chứa file exe
    """

    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent

    return Path(__file__).resolve().parent.parent


APP_DIR = get_app_dir()

# DB_DIR = APP_DIR / "database" db lưu trực tiếp trên project làm ảnh hưởng khi có nhiều người dùng
##update db lưu trên máy của từng người để không làm ảnh hương khi có nhiều nguowif dùng cùng lúc
DB_DIR = (
        Path(os.getenv("LOCALAPPDATA"))
        / "ARTs_App"
        / "database"
)

DB_PATH = DB_DIR / "app.db"


class SQLiteService:

    def __init__(self):

        DB_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        self.conn = sqlite3.connect(
            DB_PATH,
            check_same_thread=False
        )

        self.create_table()

    def create_table(self):

        cursor = self.conn.cursor()

        cursor.execute("""
                       CREATE TABLE IF NOT EXISTS data
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY
                           AUTOINCREMENT,


                           File_Date
                           TEXT,

                           EQPID
                           TEXT,
                           LOTID
                           TEXT,
                           ZONE
                           TEXT,
                           SLOT
                           TEXT,
                           FULLSITE
                           TEXT,
                           BIN
                           TEXT,
                           SCRAP
                           TEXT,
                           QTY
                           TEXT,
                           BCODE
                           TEXT,

                           Fail
                           INTEGER,
                           Handler
                           TEXT,
                           EQP
                           TEXT,
                           Model
                           TEXT
                       )
                       """)
        cursor.execute("""
                       CREATE TABLE IF NOT EXISTS eqp_master
                       (
                           EQP
                           TEXT
                           PRIMARY
                           KEY
                       )
                       """)

        cursor.execute("""
                       CREATE TABLE IF NOT EXISTS handler_master
                       (
                           Handler
                           TEXT
                           PRIMARY
                           KEY
                       )
                       """)

        cursor.execute("""
                       CREATE TABLE IF NOT EXISTS zone_master
                       (
                           Zone
                           TEXT
                           PRIMARY
                           KEY
                       )
                       """)

        cursor.execute("""
                       CREATE TABLE IF NOT EXISTS slot_master
                       (
                           Slot
                           TEXT
                           PRIMARY
                           KEY
                       )
                       """)

        cursor.execute("""
                       CREATE TABLE IF NOT EXISTS model_master
                       (
                           Model
                           TEXT
                           PRIMARY
                           KEY
                       )
                       """)

        cursor.execute("""
                       CREATE TABLE IF NOT EXISTS date_master
                       (
                           File_Date
                           TEXT
                           PRIMARY
                           KEY
                       )
                       """)

        cursor.execute("""
                       CREATE TABLE IF NOT EXISTS scrap_master
                       (
                           Scrap_Code
                           TEXT
                           PRIMARY
                           KEY
                       )
                       """)
        ####TAO BANG CHO CAC BO LOC

        self.conn.commit()

    # def clear_table(self):
    #
    #     cursor = self.conn.cursor()
    #     cursor.execute(
    #         "DROP TABLE IF EXISTS data"
    #     )
    #
    #     self.conn.commit()
    #
    #     self.create_table()
    #
    #     self.create_indexes()

    def update_master_tables(self, df):

        cursor = self.conn.cursor()

        # ===== EQP =====
        eqps = df["EQP"].dropna().astype(str).unique()
        cursor.executemany(
            "INSERT OR IGNORE INTO eqp_master(EQP) VALUES(?)",
            [(x,) for x in eqps]
        )

        # ===== Handler =====
        handlers = df["Handler"].dropna().astype(str).unique()
        cursor.executemany(
            "INSERT OR IGNORE INTO handler_master(Handler) VALUES(?)",
            [(x,) for x in handlers]
        )

        # ===== Zone =====
        zones = df["ZONE"].dropna().astype(str).unique()
        cursor.executemany(
            "INSERT OR IGNORE INTO zone_master(Zone) VALUES(?)",
            [(x,) for x in zones]
        )

        # ===== Slot =====
        slots = df["SLOT"].dropna().astype(str).unique()
        cursor.executemany(
            "INSERT OR IGNORE INTO slot_master(Slot) VALUES(?)",
            [(x,) for x in slots]
        )

        # ===== Model =====
        models = df["Model"].dropna().astype(str).unique()
        cursor.executemany(
            "INSERT OR IGNORE INTO model_master(Model) VALUES(?)",
            [(x,) for x in models]
        )

        # ===== Date =====
        dates = df["File_Date"].dropna().astype(str).unique()
        cursor.executemany(
            "INSERT OR IGNORE INTO date_master(File_Date) VALUES(?)",
            [(x,) for x in dates]
        )

        # ===== Scrap (giữ logic, không vectorize ở level 2) =====
        scrap_codes = set()

        for scrap_text in df["SCRAP"].dropna():
            scrap_text = str(scrap_text).strip()

            if scrap_text == "-":
                continue

            for item in scrap_text.split(","):
                item = item.strip()
                if not item:
                    continue

                code = item.split(":")[0].strip()

                if code == "0":
                    code = "0000"

                if code.isdigit() and len(code) == 4:
                    scrap_codes.add(code)

        cursor.executemany(
            "INSERT OR IGNORE INTO scrap_master(Scrap_Code) VALUES(?)",
            [(x,) for x in scrap_codes]
        )

        self.conn.commit()

    def insert_dataframe(self, df):

        cursor = self.conn.cursor()

        cursor.execute("BEGIN")

        try:
            self.update_master_tables(df)

            df.to_sql(
                "data",
                self.conn,
                if_exists="append",
                index=False,
                chunksize=100000,
                # method="multi"
            )

            self.conn.commit()

        except Exception as e:
            self.conn.rollback()
            raise e
        # self.create_indexes()


    def create_indexes(self):

        cursor = self.conn.cursor()

        cursor.execute("""
                       CREATE INDEX IF NOT EXISTS idx_eqp
                           ON data (EQP)
                       """)

        cursor.execute("""
                       CREATE INDEX IF NOT EXISTS idx_model
                           ON data (Model)
                       """)

        cursor.execute("""
                       CREATE INDEX IF NOT EXISTS idx_handler
                           ON data (Handler)
                       """)

        # mới
        cursor.execute("""
                       CREATE INDEX IF NOT EXISTS idx_eqp_handler_date
                           ON data (EQP, Handler, File_Date)
                       """)

        cursor.execute("""
                       CREATE INDEX IF NOT EXISTS idx_eqp_date
                           ON data (EQP, File_Date)
                       """)
        cursor.execute("""
                       CREATE INDEX IF NOT EXISTS idx_file_date_eqp
                           ON data (File_Date, EQP)
                       """)

        self.conn.commit()

    def get_all_data(self):

        cursor = self.conn.cursor()

        cursor.execute(
            "SELECT * FROM data"
        )

        return cursor.fetchall()

    def get_headers(self):

        cursor = self.conn.cursor()

        cursor.execute(
            "PRAGMA table_info(data)"
        )

        return [
            row[1]
            for row in cursor.fetchall()
        ]

    def close(self):

        if self.conn:
            self.conn.close()

    ##### LOẠI BỎ DỮ LIỆU TRÙNG LẶP CHO BỘ LỌC
    def get_distinct_values(
            self,
            column_name
    ):

        cursor = self.conn.cursor()

        table_map = {
            "EQP": ("eqp_master", "EQP"),
            "Handler": ("handler_master", "Handler"),
            "ZONE": ("zone_master", "Zone"),
            "SLOT": ("slot_master", "Slot"),
            "Model": ("model_master", "Model"),
            "File_Date": ("date_master", "File_Date")
        }

        table_name, field_name = table_map[column_name]

        if column_name == "SLOT":

            cursor.execute(
                f"""
                SELECT {field_name}
                FROM {table_name}
                ORDER BY CAST({field_name} AS INTEGER)
                """
            )

        else:

            cursor.execute(
                f"""
                SELECT {field_name}
                FROM {table_name}
                ORDER BY {field_name}
                """
            )

        return [
            str(row[0])
            for row in cursor.fetchall()
        ]

    ####LẤY SCRAP CODE CHO BỘ LỌC
    def get_scrap_codes(self):

        cursor = self.conn.cursor()

        cursor.execute("""
                       SELECT Scrap_Code
                       FROM scrap_master
                       ORDER BY CAST(Scrap_Code AS INTEGER)
                       """)

        return [row[0] for row in cursor.fetchall()]

    ####THOONGS KE DU LIEUU CHO HANDLER

    def get_handler_monthly_summary(
            self,
            eqp,
            handler
    ):

        cursor = self.conn.cursor()

        cursor.execute(
            """
            SELECT
                ZONE, COALESCE (
                SUM (CAST (QTY AS INTEGER)), 0
                ) AS qty, COALESCE (
                SUM (CAST (Fail AS INTEGER)), 0
                ) AS fail
            FROM data
            WHERE EQP = ?
              AND Handler = ?
            GROUP BY ZONE
            """,
            (
                eqp,
                str(handler)
            )
        )

        zone_data = {
            row[0]: (
                int(row[1] or 0),
                int(row[2] or 0)
            )
            for row in cursor.fetchall()
        }

        result = []

        for zone in ["A", "B", "C", "D", "E", "F"]:
            qty, fail = zone_data.get(
                zone,
                (0, 0)
            )

            passed = qty - fail

            yield_rate = (
                round(
                    passed * 100 / qty,
                    2
                )
                if qty > 0
                else 0
            )

            result.append(
                (
                    zone,
                    qty,
                    passed,
                    fail,
                    f"{yield_rate:.2f}%"
                )
            )

        return result

    ###daily summary

    def get_handler_daily_summary(
            self,
            eqp,
            handler,
            file_date
    ):

        cursor = self.conn.cursor()

        cursor.execute(
            """
            SELECT
                ZONE, COALESCE (
                SUM (CAST (QTY AS INTEGER)), 0
                ) AS qty, COALESCE (
                SUM (CAST (Fail AS INTEGER)), 0
                ) AS fail
            FROM data
            WHERE EQP = ?
              AND Handler = ?
              AND File_Date = ?
            GROUP BY ZONE
            """,
            (
                eqp,
                str(handler),
                file_date
            )
        )

        zone_data = {
            row[0]: (
                int(row[1] or 0),
                int(row[2] or 0)
            )
            for row in cursor.fetchall()
        }

        result = []

        for zone in ["A", "B", "C", "D", "E", "F"]:
            qty, fail = zone_data.get(
                zone,
                (0, 0)
            )

            passed = qty - fail

            yield_rate = (
                round(
                    passed * 100 / qty,
                    2
                )
                if qty > 0
                else 0
            )

            result.append(
                (
                    zone,
                    qty,
                    passed,
                    fail,
                    f"{yield_rate:.2f}%"
                )
            )

        return result

    ####HET TAB HANDLER

    ####LAY DU LIEU CHO TAB SUMMARY
    def get_summary_data(self, eqp):

        cursor = self.conn.cursor()

        error_codes = self.get_scrap_codes()

        daily_summary = {}

        # ==================================================
        # Query 1: SQLite tổng hợp Qty/Fail theo ngày
        # ==================================================

        cursor.execute(
            """
            SELECT File_Date,
                   COALESCE(
                           SUM(CAST(QTY AS INTEGER)),
                           0
                   ) AS qty,
                   COALESCE(
                           SUM(CAST(Fail AS INTEGER)),
                           0
                   ) AS fail
            FROM data
            WHERE EQP = ?
            GROUP BY File_Date
            """,
            (eqp,)
        )

        for file_date, qty, fail in cursor.fetchall():
            daily_summary[file_date] = {
                "qty": int(qty or 0),
                "fail": int(fail or 0),
                "codes": {
                    code: 0
                    for code in error_codes
                }
            }

        # ==================================================
        # Query 2: Chỉ lấy SCRAP để đếm mã lỗi
        # ==================================================

        cursor.execute(
            """
            SELECT File_Date,
                   SCRAP
            FROM data
            WHERE EQP = ?
              AND SCRAP IS NOT NULL
              AND SCRAP != ''
              AND SCRAP != '-'
            """,
            (eqp,)
        )

        for file_date, scrap_text in cursor:

            if file_date not in daily_summary:
                continue

            scrap_text = str(scrap_text).strip()

            for item in scrap_text.split(","):

                item = item.strip()

                if not item:
                    continue

                code = item.split(":")[0].strip()

                if code == "0":
                    code = "0000"

                if code in daily_summary[file_date]["codes"]:
                    daily_summary[file_date]["codes"][code] += 1

        # ==================================================
        # Tạo kết quả trả về
        # ==================================================

        result = []

        for file_date in sorted(daily_summary.keys()):

            qty = daily_summary[file_date]["qty"]

            fail = daily_summary[file_date]["fail"]

            out = qty - fail

            yield_rate = (
                round(
                    out * 100 / qty,
                    2
                )
                if qty > 0
                else 0
            )

            row = [
                file_date,
                qty,
                out,
                fail,
                f"{yield_rate:.2f}%"
            ]

            for code in error_codes:
                count = daily_summary[file_date]["codes"][code]

                row.append(
                    ""
                    if count == 0
                    else count
                )

            result.append(row)

        return result

    ####LAY DU LIEU CHO 4 HANDLER
    def get_handler_summary_data(
            self,
            eqp,
            handler
    ):

        cursor = self.conn.cursor()

        error_codes = self.get_scrap_codes()

        daily_summary = {}

        # ==========================================
        # Query 1
        # Tổng hợp Qty/Fail theo ngày
        # ==========================================

        cursor.execute(
            """
            SELECT File_Date,
                   COALESCE(
                           SUM(CAST(QTY AS INTEGER)),
                           0
                   ) AS qty,
                   COALESCE(
                           SUM(CAST(Fail AS INTEGER)),
                           0
                   ) AS fail
            FROM data
            WHERE EQP = ?
              AND Handler = ?
            GROUP BY File_Date
            """,
            (
                eqp,
                str(handler)
            )
        )

        for file_date, qty, fail in cursor.fetchall():
            daily_summary[file_date] = {
                "qty": int(qty or 0),
                "fail": int(fail or 0),
                "codes": {
                    code: 0
                    for code in error_codes
                }
            }

        # ==========================================
        # Query 2
        # Chỉ xử lý Scrap
        # ==========================================

        cursor.execute(
            """
            SELECT File_Date,
                   SCRAP
            FROM data
            WHERE EQP = ?
              AND Handler = ?
              AND SCRAP IS NOT NULL
              AND SCRAP != ''
              AND SCRAP != '-'
            """,
            (
                eqp,
                str(handler)
            )
        )

        for file_date, scrap_text in cursor:

            if file_date not in daily_summary:
                continue

            scrap_text = str(scrap_text).strip()

            for item in scrap_text.split(","):

                item = item.strip()

                if not item:
                    continue

                code = item.split(":")[0].strip()

                if code == "0":
                    code = "0000"

                if code in daily_summary[file_date]["codes"]:
                    daily_summary[file_date]["codes"][code] += 1

        # ==========================================
        # Tạo kết quả trả về
        # ==========================================

        result = []

        for file_date in sorted(daily_summary.keys()):

            qty = daily_summary[file_date]["qty"]

            fail = daily_summary[file_date]["fail"]

            out = qty - fail

            yield_rate = (
                round(
                    out * 100 / qty,
                    2
                )
                if qty > 0
                else 0
            )

            row = [
                file_date,
                qty,
                out,
                fail,
                f"{yield_rate:.2f}%"
            ]

            for code in error_codes:
                count = daily_summary[file_date]["codes"][code]

                row.append(
                    ""
                    if count == 0
                    else count
                )

            result.append(row)

        return result

    ####DU LIEU PPM CHO SUMMARY (TAT CA CAC HANDLER)
    def get_ppm_summary_data(
            self,
            summary_data
    ):

        result = []

        for row in summary_data:

            file_date = row[0]

            qty = int(row[1] or 0)

            out = row[2]

            fail = row[3]

            yield_rate = row[4]

            ppm_row = [
                file_date,
                qty,
                out,
                fail,
                yield_rate
            ]

            for value in row[5:]:
                error_qty = (
                    int(value)
                    if value != ""
                    else 0
                )

                ppm = (
                    round(
                        error_qty * 1000000 / qty,
                        0
                    )
                    if qty > 0
                    else 0
                )

                ppm_row.append(
                    "" if ppm == 0 else int(ppm)
                )

            result.append(
                ppm_row
            )

        return result

    def get_ppm_headers(self):

        return [
            "Date",
            "In",
            "Out",
            "Fail",
            "Cum Yield"
        ] + self.get_scrap_codes()

    ####DU LIEU PPM CHO 4 HANDLER
    def get_handler_ppm_summary_data(
            self,
            summary_data
    ):

        result = []

        for row in summary_data:

            qty = int(row[1] or 0)

            ppm_row = row[:5]

            for value in row[5:]:
                error_qty = (
                    int(value)
                    if value != ""
                    else 0
                )

                ppm = (
                    round(
                        error_qty * 1000000 / qty,
                        0
                    )
                    if qty > 0
                    else 0
                )

                ppm_row.append(
                    "" if ppm == 0 else int(ppm)
                )

            result.append(ppm_row)

        return result

    def get_summary_headers(self):

        return [
            "Date",
            "In",
            "Out",
            "Fail",
            "Cum Yield"
        ] + self.get_scrap_codes()

    ####CHUYEN SANG TAB ANALYZE
    ##tong hop theo tung thiet bi trong thang
    def get_monthly_eqp_summary(self):

        cursor = self.conn.cursor()

        cursor.execute("""
                       SELECT EQP,
                              COALESCE(
                                      SUM(CAST(QTY AS INTEGER)),
                                      0
                              ),
                              COALESCE(
                                      SUM(CAST(Fail AS INTEGER)),
                                      0
                              )
                       FROM data
                       GROUP BY EQP
                       ORDER BY EQP
                       """)

        result = []

        total_in = 0
        total_fail = 0

        for eqp, qty, fail in cursor.fetchall():
            qty = int(qty or 0)

            fail = int(fail or 0)

            out = qty - fail

            ppm = (
                round(
                    fail * 1000000 / qty,
                    1
                )
                if qty > 0
                else 0
            )

            yield_rate = (
                round(
                    out * 100 / qty,
                    2
                )
                if qty > 0
                else 0
            )

            result.append(
                [
                    eqp,
                    qty,
                    out,
                    fail,
                    ppm,
                    f"{yield_rate:.2f}%"
                ]
            )

            total_in += qty
            total_fail += fail

        total_out = total_in - total_fail

        total_ppm = (
            round(
                total_fail * 1000000 / total_in,
                1
            )
            if total_in > 0
            else 0
        )

        total_yield = (
            round(
                total_out * 100 / total_in,
                2
            )
            if total_in > 0
            else 0
        )

        result.append(
            [
                "Total",
                total_in,
                total_out,
                total_fail,
                total_ppm,
                f"{total_yield:.2f}%"
            ]
        )

        return result

    def get_monthly_eqp_headers(self):

        return [
            "EQP ID",
            "In",
            "Out",
            "Fail Qty",
            "Fail PPM",
            "Yield"
        ]

    ###TONG HOP DU LIEU CAC MAY THEO TUNG NGAY DUOC CHON
    def get_daily_eqp_summary(
            self,
            file_date
    ):

        cursor = self.conn.cursor()

        cursor.execute(
            """
            SELECT EQP,
                   SUM(CAST(QTY AS INTEGER)),
                   SUM(CAST(Fail AS INTEGER))
            FROM data
            WHERE File_Date = ?
            GROUP BY EQP
            ORDER BY EQP
            """,
            (file_date,)
        )

        result = []

        total_in = 0
        total_fail = 0

        for eqp, qty, fail in cursor.fetchall():
            qty = int(qty or 0)
            fail = int(fail or 0)

            out = qty - fail

            ppm = (
                round(fail * 1000000 / qty, 0)
                if qty > 0
                else 0
            )

            yield_rate = (
                round(out * 100 / qty, 2)
                if qty > 0
                else 0
            )

            result.append([
                eqp,
                qty,
                out,
                fail,
                int(ppm),
                f"{yield_rate:.2f}%"
            ])

            total_in += qty
            total_fail += fail

        total_out = total_in - total_fail

        total_ppm = (
            round(
                total_fail * 1000000 / total_in,
                0
            )
            if total_in > 0
            else 0
        )

        total_yield = (
            round(
                total_out * 100 / total_in,
                2
            )
            if total_in > 0
            else 0
        )

        result.append([
            "Total",
            total_in,
            total_out,
            total_fail,
            int(total_ppm),
            f"{total_yield:.2f}%"
        ])

        return result

    def get_monthly_eqp_headers(self):

        return [
            "EQP",
            "In",
            "Out",
            "Fail",
            "Fail PPM",
            "Yield"
        ]

##################################      ĐÃ TỐI ƯU ĐẾN ĐÂY

###tổng hợp số liệu từng mã lỗi
# def get_daily_error_monitoring(
#         self,
#         eqp,
#         error_codes
# ):
#     print("SQL-1")
#     print("eqp =", eqp)
#     print("errors =", error_codes)
#
#     if not error_codes:
#         return []
#
#     print("SQL-2")
#
#     if not error_codes:
#         return []
#     print("SQL-2.5")
#     print(hasattr(self, "db_path"))
#     cur = self.conn.cursor()
#
#     error_sql = []
#
#     for code in error_codes:
#         error_sql.append(
#             f"""
#             SUM(
#                 CASE
#                 WHEN Error_Code='{code}'
#                 THEN 1
#                 ELSE 0
#                 END
#             ) AS [{code}]
#             """
#         )
#
#     error_part = ",".join(
#         error_sql
#     )
#
#     sql = f"""
#     SELECT
#         Date,
#
#         COUNT(*) AS In_Qty,
#
#         ROUND(
#             (
#                 COUNT(*) -
#                 SUM(
#                     CASE
#                     WHEN Result='FAIL'
#                     THEN 1
#                     ELSE 0
#                     END
#                 )
#             ) * 100.0 /
#             COUNT(*),
#             2
#         ) AS Yield,
#
#         {error_part}
#
#     FROM data
#
#     WHERE EQP_ID=?
#
#     GROUP BY Date
#
#     ORDER BY Date
#     """
#
#     print(sql)
#     print("SQL-3")
#     cur.execute(
#         sql,
#         (eqp,)
#     )
#
#     print("SQL-4")
#     rows = cur.fetchall()
#     print("SQL-5")
#     print(rows[:3])
#
#
#     return rows