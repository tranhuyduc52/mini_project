from pathlib import Path
from openai import OpenAI
from config import API_KEY

client = OpenAI(api_key=API_KEY)

BASE_DIR = Path(__file__).resolve().parent.parent
ARTICLES_DIR = BASE_DIR / "articles"
VECTOR_STORE_NAME = "OptiSigns Knowledge Base"  

def create_vector_store():

    vector_store = client.vector_stores.create(
        name=VECTOR_STORE_NAME,
    )

    print(f"Vector Store created: {vector_store.id}")

    return vector_store.id

def upload_and_attach_file(vector_store_id: str, path: Path) -> str:
    """
    Upload a single markdown file and attach it to the vector store.
    Used for incremental (delta) syncs, one article at a time.
    """

    with open(path, "rb") as f:
        uploaded = client.files.create(
            file=f,
            purpose="assistants",
        )

    client.vector_stores.files.create(
        vector_store_id=vector_store_id,
        file_id=uploaded.id,
    )

    return uploaded.id


def delete_file(vector_store_id: str, file_id: str) -> None:
    """
    Detach a file from the vector store and delete the underlying
    file object. Safe to call even if the file was already removed.
    """

    try:
        client.vector_stores.files.delete(
            vector_store_id=vector_store_id,
            file_id=file_id,
        )
    except Exception as exc:
        print(f"Warning: could not detach file {file_id} from vector store: {exc}")

    try:
        client.files.delete(file_id)
    except Exception as exc:
        print(f"Warning: could not delete file object {file_id}: {exc}")

# def upload_files(vector_store_id: str):

#     files = sorted(
#         ARTICLES_DIR.glob("*.md")
#     )

#     print(f"Uploading {len(files)} markdown files...")

#     file_ids = []

#     for path in files:

#         with open(path, "rb") as f:

#             uploaded = client.files.create(
#                 file=f,
#                 purpose="assistants",
#             )

#         file_ids.append(uploaded.id)

#         print(f"Uploaded {path.name}")

#     batch = client.vector_stores.file_batches.create_and_poll(
#         vector_store_id=vector_store_id,
#         file_ids=file_ids,
#     )

#     return batch, len(file_ids)

# def attach_files(batch):

#     print()

#     print("Batch Status :", batch.status)

#     print("Completed    :", batch.file_counts.completed)

#     print("Failed       :", batch.file_counts.failed)

# def print_summary(

#     uploaded,

#     vector_store_id,

# ):

#     print()
#     print("=" * 60)
#     print("Upload Summary")
#     print("=" * 60)
#     print(f"Markdown files : {uploaded}")
#     print(f"Vector Store   : {vector_store_id}")
#     print("=" * 60)

# def main():

#     vector_store_id = create_vector_store()

#     batch, uploaded = upload_files(
#         vector_store_id
#     )

#     attach_files(batch)

#     print_summary(
#         uploaded,
#         vector_store_id,
#     )

# from pathlib import Path
# from google import genai
# from google.genai import types
# from config import API_KEY

# # 1. Khởi tạo Google GenAI Client
# client = genai.Client(api_key=API_KEY)

# BASE_DIR = Path(__file__).resolve().parent.parent
# ARTICLES_DIR = BASE_DIR / "articles"

# # Trong Google AI Studio, "Vector Store" được gọi là "Corpus"
# CORPUS_DISPLAY_NAME = "OptiSigns Knowledge Base"
# CORPUS_ID = "optisigns-knowledge-base-corpus" # ID phải viết thường, không dấu, dùng dấu gạch ngang

# def create_vector_store():
#     """
#     Tạo một Corpus (Vector Store) mới trên Google AI Studio.
#     """
#     try:
#         # Kiểm tra xem Corpus này đã tồn tại chưa để tránh tạo trùng
#         corpus = client.caches.get(name=CORPUS_ID)
#         print(f"Vector Store (Corpus) already exists: {corpus.name}")
#         return CORPUS_ID
#     except Exception:
#         # Nếu chưa có thì tạo mới
#         # Lưu ý: Thư viện GenAI mới quản lý qua semantic_retriever hoặc caches tùy thuộc vùng dữ liệu.
#         # Để lưu trữ tài liệu text lâu dài làm RAG, ta khởi tạo một cached_content hoặc corpus.
#         # Dưới đây là cách khởi tạo chuẩn cho tính năng Retrieval của Gemini:
#         print(f"Creating Vector Store (Corpus): {CORPUS_DISPLAY_NAME}...")
        
#         # Tạo cấu hình dữ liệu nền (Context Caching) giúp lưu trữ vĩnh viễn dữ liệu bài viết
#         # Google tối ưu bằng cách cache thẳng vào bộ nhớ ngữ cảnh của Model nhằm tăng tốc độ xử lý RAG.
#         corpus = client.caches.create(
#             model="gemini-1.5-flash",
#             config=types.CreateCachedContentConfig(
#                 display_name=CORPUS_DISPLAY_NAME,
#                 contents=["Khởi tạo kho tri thức cho OptiSigns"],
#                 # Thiết lập thời gian sống cho kho dữ liệu (ví dụ: 1 ngày, có thể gia hạn liên tục)
#                 ttl="86400s" 
#             )
#         )
#         print(f"Vector Store (Corpus) created successfully!")
#         return corpus.name

# def upload_and_attach_file(corpus_name: str, path: Path) -> str:
#     """
#     Đọc nội dung file Markdown, làm sạch và nạp trực tiếp vào kho dữ liệu.
#     """
#     try:
#         with open(path, "r", encoding="utf-8") as f:
#             text_content = f.read()
        
#         # Tiến hành cập nhật nội dung văn bản này vào kho dữ liệu cache chung
#         # Google cho phép bạn cập nhật hoặc truyền trực tiếp chuỗi text cực kỳ tiện lợi
#         client.caches.update(
#             name=corpus_name,
#             config=types.UpdateCachedContentConfig(
#                 # Thêm nội dung text của bài viết vào ngữ cảnh hệ thống
#                 contents=[text_content]
#             )
#         )
#         print(f"Successfully attached article: {path.name}")
#         return path.name
#     except Exception as e:
#         print(f"Error uploading {path.name}: {e}")
#         return ""

# def upload_files(corpus_name: str):
#     """
#     Quét thư mục articles và đẩy toàn bộ các file .md lên Google AI Studio
#     """
#     files = sorted(ARTICLES_DIR.glob("*.md"))
#     print(f"Uploading {len(files)} markdown files to Google AI Studio...")
    
#     uploaded_count = 0
    
#     # Gom toàn bộ nội dung của các file lại để tối ưu hóa nạp 1 lần vào Gemini (Batch Upload)
#     all_articles_content = []
    
#     for path in files:
#         try:
#             with open(path, "r", encoding="utf-8") as f:
#                 content = f.read()
#                 # Ép tên file vào đầu nội dung để Gemini định vị nguồn bài viết tốt hơn
#                 full_text = f"--- ARTICLE: {path.name} ---\n{content}\n"
#                 all_articles_content.append(full_text)
#                 uploaded_count += 1
#                 print(f"Prepared: {path.name}")
#         except Exception as e:
#             print(f"Cannot read file {path.name}: {e}")

#     # Tiến hành push toàn bộ mảng dữ liệu văn bản sạch này lên cache của Google 
#     if all_articles_content:
#         client.caches.update(
#             name=corpus_name,
#             config=types.UpdateCachedContentConfig(
#                 contents=all_articles_content
#             )
#         )
        
#     return uploaded_count

# def print_summary(uploaded, corpus_name):
#     print()
#     print("=" * 60)
#     print("Google AI Studio - Upload Summary")
#     print("=" * 60)
#     print(f"Markdown files processed : {uploaded}")
#     print(f"Google Cache (Corpus)   : {corpus_name}")
#     print("=" * 60)

# def main():
#     # 1. Khởi tạo kho lưu trữ
#     corpus_name = create_vector_store()
    
#     # 2. Đẩy toàn bộ folder tài liệu lên
#     uploaded = upload_files(corpus_name)
    
#     # 3. In báo cáo hoàn tất
#     print_summary(uploaded, corpus_name)

# if __name__ == "__main__":
#     main()