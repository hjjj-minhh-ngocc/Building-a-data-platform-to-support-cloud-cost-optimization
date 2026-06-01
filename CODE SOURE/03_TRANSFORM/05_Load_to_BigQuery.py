import os
import pandas as pd
import pyodbc
from google.cloud import bigquery
from google.oauth2 import service_account
import traceback

server = r'PC'
database = 'cap2pj'
driver = '{ODBC Driver 18 for SQL Server}'

conn_str = f'DRIVER={driver};SERVER={server};DATABASE={database};Trusted_Connection=yes;Encrypt=no;TrustServerCertificate=yes'
conn = pyodbc.connect(conn_str, autocommit=True)
cursor = conn.cursor()

# Lấy danh sách schema + table
cursor.execute("""
    SELECT TABLE_SCHEMA, TABLE_NAME
    FROM INFORMATION_SCHEMA.TABLES
    WHERE TABLE_TYPE = 'BASE TABLE'
    AND TABLE_CATALOG = DB_NAME()  -- đảm bảo chỉ database hiện tại
""")
tables = cursor.fetchall()
print(f"📋 Đang chuẩn bị đẩy {len(tables)} bảng lên BigQuery...")

# ==========================
# 2️⃣ Kết nối BigQuery
# ==========================
json_key_path = os.path.join(os.getcwd(), "cap2-project-478006-2ba39daf2235.json")
credentials = service_account.Credentials.from_service_account_file(json_key_path)
client = bigquery.Client(credentials=credentials, project=credentials.project_id)

dataset_id = "cap2_pricing"  # dataset bạn đã tạo trong BigQuery

# ==========================
# 3️⃣ Đẩy từng bảng lên BigQuery (với kiểm tra kỹ)
# ==========================
for schema, table_name in tables:
    full_table = f"[{schema}].[{table_name}]"
    print(f"\n🚀 Đang xử lý bảng: {schema}.{table_name} -> {full_table}")

    # 0) kiểm tra số dòng trước
    try:
        count_query = f"SELECT COUNT(*) FROM {full_table}"
        cursor.execute(count_query)
        count = cursor.fetchone()[0]
        print(f"   → Số dòng (COUNT): {count}")
    except Exception as e_count:
        print(f"⚠️ Lỗi khi count bảng {full_table}: {e_count}")
        print("Chi tiết lỗi:")
        traceback.print_exc()
        # Thay vì skip thẳng, ta cố đọc tiếp (nhưng bạn có thể continue)
        # continue

    # Nếu bảng rỗng thì bỏ qua
    if count == 0:
        print(f"⚠️ Bỏ qua {schema}.{table_name} vì rỗng (COUNT=0).")
        continue

    # Đọc dữ liệu từ SQL Server (dùng schema đầy đủ)
    query = f"SELECT * FROM {full_table}"
    try:
        df = pd.read_sql(query, conn)
    except Exception as e:
        print(f"❌ Lỗi khi đọc bảng {full_table} với pandas:")
        print(e)
        traceback.print_exc()
        continue

    # Kiểm tra df.empty và in head nếu không rỗng
    if df.empty:
        print(f"⚠️ DataFrame trả về rỗng từ pandas cho bảng {full_table} mặc dù COUNT>0.")
        print("Bạn có thể kiểm tra lại quyền truy cập / types đặc biệt (XML, geography...)")
        # In thông tin cột để debug
        try:
            # Thử lấy tên cột bằng query tối giản
            cursor.execute(f"SELECT TOP 1 * FROM {full_table}")
            cols = [col[0] for col in cursor.description]
            print("Tên cột (cursor.description):", cols)
        except Exception:
            print("Không thể lấy column description.")
        continue

    print(f"   → Đọc thành công: {len(df)} dòng, {len(df.columns)} cột.")
    # Optional: show dtypes to debug mismatches
    print("   → Dtypes preview:")
    print(df.dtypes.head(20))

    # Tên bảng trên BigQuery = tên bảng SQL Server (bạn có thể sanitize nếu cần)
    # BigQuery table id: project.dataset.table
    bq_table_id = f"{client.project}.{dataset_id}.{table_name}"

    # Tự động tạo/ghi đè bảng nếu chưa có
    job_config = bigquery.LoadJobConfig(
        write_disposition="WRITE_TRUNCATE",
    )

    # Upload DataFrame
    try:
        job = client.load_table_from_dataframe(df, bq_table_id, job_config=job_config)
        job.result()
        print(f"✅ Đã đẩy bảng {schema}.{table_name} ({len(df)} dòng) lên BigQuery.")
    except Exception as e_bq:
        print(f"❌ Lỗi khi upload bảng {schema}.{table_name} lên BigQuery:")
        print(e_bq)
        traceback.print_exc()
        continue

conn.close()
print("\n🎉 Hoàn tất upload tất cả bảng!")
