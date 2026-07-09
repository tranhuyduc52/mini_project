from scrape import scrape_articles
from upload_vector_store import upload_vector_store

def main():
    scrape_articles()
    upload_vector_store()

if __name__ == "__main__":
    main()