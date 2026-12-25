"""Downloads the search model once (about 0.22 GB):  python -m scripts.get_model"""
from app.ai.semantic import MODEL, load
from app.config import get_settings

if __name__ == "__main__":
    load(download=True)
    print(f"{MODEL} is in {get_settings().model_dir}. Restart the application to use it.")
