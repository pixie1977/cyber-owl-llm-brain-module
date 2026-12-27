"""
Скрипт для индексации PDF и TXT-документов в Qdrant с помощью Hugging Face embeddings.
Поддерживает передачу пути к файлу или папке через аргумент командной строки.
"""

import sys
from pathlib import Path
from typing import List

import click
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_qdrant import QdrantVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams

from app.core.logger import get_logger

log = get_logger(__name__)

# --- КОНФИГУРАЦИЯ ---
QDRANT_URL = "http://localhost:6333"
COLLECTION_NAME = "jet_knowledge_base"
EMBEDDING_MODEL_NAME = "intfloat/multilingual-e5-small"
VECTOR_SIZE = 384  # Размер эмбеддингов для модели multilingual-e5-small


def _split_documents(loader_docs, chunk_size: int, chunk_overlap: int) -> List:
    """Разбивает загруженные документы на перекрывающиеся фрагменты."""
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=chunk_overlap
    )
    return text_splitter.split_documents(loader_docs)


def _embed_and_upload(docs: List, collection_name: str) -> bool:
    """Создаёт эмбеддинги и загружает документы в Qdrant."""
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL_NAME)
    try:
        QdrantVectorStore.from_documents(
            docs,
            embeddings,
            url=QDRANT_URL,
            collection_name=collection_name,
        )
        return True
    except Exception as e:
        log.error("Ошибка при загрузке в Qdrant: %s", e)
        return False


def load_single_txt(file_path: Path, collection_name: str = COLLECTION_NAME) -> List:
    """
    Загружает и разбивает один TXT-файл на фрагменты и загружает в Qdrant.

    Args:
        file_path (Path): Путь к текстовому файлу.
        collection_name (str): Имя коллекции Qdrant.

    Returns:
        List: Список обработанных документов.
    """
    log.info("Обработка текстового файла: %s", file_path)
    try:
        loader = TextLoader(str(file_path), encoding="utf-8")
        documents = loader.load()
    except Exception as e:
        log.error("Ошибка при загрузке TXT-файла %s: %s", file_path, e)
        return []

    docs = _split_documents(documents, chunk_size=700, chunk_overlap=100)

    if not _embed_and_upload(docs, collection_name):
        return []

    log.info("Успешно загружено %d фрагментов из %s", len(docs), file_path.name)
    return docs


def load_single_pdf(file_path: Path) -> List:
    """
    Загружает и разбивает один PDF-файл.

    Args:
        file_path (Path): Путь к PDF-файлу.

    Returns:
        List: Список документов.
    """
    log.info("Обработка PDF-файла: %s", file_path)
    loader = PyPDFLoader(str(file_path))
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    try:
        return loader.load_and_split(text_splitter)
    except Exception as e:
        log.error("Ошибка при загрузке PDF %s: %s", file_path, e)
        return []


def load_pdfs_from_directory(directory: Path) -> List:
    """
    Рекурсивно загружает все PDF-файлы из директории.

    Args:
        directory (Path): Путь к папке с PDF.

    Returns:
        List: Список всех документов.
    """
    all_docs = []
    pdf_files = list(directory.rglob("*.pdf"))
    if not pdf_files:
        log.warning("В папке %s не найдено PDF-файлов.", directory)
        return all_docs

    log.info("Найдено %d PDF-файлов. Загрузка...", len(pdf_files))
    for pdf_file in pdf_files:
        docs = load_single_pdf(pdf_file)
        all_docs.extend(docs)

    return all_docs


def load_txts_from_directory(directory: Path, collection_name: str = COLLECTION_NAME) -> List:
    """
    Рекурсивно загружает все TXT-файлы из директории.

    Args:
        directory (Path): Путь к папке с TXT.
        collection_name (str): Имя коллекции Qdrant.

    Returns:
        List: Список всех документов.
    """
    all_docs = []
    txt_files = list(directory.rglob("*.txt"))
    if not txt_files:
        log.warning("В папке %s не найдено TXT-файлов.", directory)
        return all_docs

    log.info("Найдено %d TXT-файлов. Загрузка...", len(txt_files))
    for txt_file in txt_files:
        docs = load_single_txt(txt_file, collection_name)
        all_docs.extend(docs)

    return all_docs


@click.command()
@click.argument(
    "path",
    type=click.Path(exists=True, file_okay=True, dir_okay=True, path_type=Path),
)
def ingest_docs(path: Path):
    """
    Индексирует PDF и TXT-документы в векторную базу Qdrant.

    PATH: Путь к файлу (.pdf/.txt) или папке с документами.
    """
    # Инициализация клиента Qdrant
    log.info("Подключение к Qdrant: %s", QDRANT_URL)
    client = QdrantClient(QDRANT_URL)

    # Создание коллекции, если не существует
    if not client.collection_exists(COLLECTION_NAME):
        log.info("Создаётся коллекция: %s (размер: %d)", COLLECTION_NAME, VECTOR_SIZE)
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
        )
    else:
        log.info("Коллекция %s уже существует. Данные будут добавлены.", COLLECTION_NAME)

    # Загрузка документов
    documents = []

    if path.is_file():
        log.info("Обработка одного файла: %s", path)
        if path.suffix.lower() == ".pdf":
            documents = load_single_pdf(path)
        elif path.suffix.lower() == ".txt":
            documents = load_single_txt(path)
        else:
            log.error("Неподдерживаемый формат файла: %s", path.suffix)
            sys.exit(1)
    else:
        log.info("Обработка папки: %s", path)
        pdf_docs = load_pdfs_from_directory(path)
        txt_docs = load_txts_from_directory(path)
        documents = pdf_docs + txt_docs

    if not documents:
        log.error("Нет документов для загрузки.")
        sys.exit(1)

    # Загрузка PDF-документов в Qdrant (TXT уже загружены в load_single_txt)
    pdf_docs = [doc for doc in documents if doc.metadata.get("source", "").endswith(".pdf")]
    if pdf_docs:
        log.info("Загрузка %d PDF-фрагментов в Qdrant...", len(pdf_docs))
        if not _embed_and_upload(pdf_docs, COLLECTION_NAME):
            sys.exit(1)

    log.info("Обработка завершена. Всего обработано: %d документов.", len(documents))


if __name__ == "__main__":
    ingest_docs()
