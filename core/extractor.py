"""Extrator de texto e tabelas de arquivos PDF"""

import re
import os
from pathlib import Path

# Tenta importar pdfplumber; fallback pra rastreamento de erro claro
try:
    import pdfplumber
    HAS_PDFPLUMBER = True
except ImportError:
    HAS_PDFPLUMBER = False


def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extrai todo o texto de um PDF usando pdfplumber.
    Retorna string completa com \n entre paginas.
    """
    if not HAS_PDFPLUMBER:
        raise ImportError(
            "pdfplumber nao instalado. Rode: pip install pdfplumber"
        )

    pdf_path = str(pdf_path)
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF nao encontrado: {pdf_path}")

    pages_text = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text()
            if text:
                pages_text.append(text)
            elif DEBUG:
                print(f"[debug] pagina {i+1} sem texto extraido")

    return "\n\n".join(pages_text)


def extract_tables_from_pdf(pdf_path: str) -> list[list[list[str]]]:
    """
    Extrai tabelas de um PDF usando pdfplumber.
    Retorna lista de tabelas, cada tabela eh lista de linhas (listas de strings).
    """
    if not HAS_PDFPLUMBER:
        raise ImportError(
            "pdfplumber nao instalado. Rode: pip install pdfplumber"
        )

    pdf_path = str(pdf_path)
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF nao encontrado: {pdf_path}")

    all_tables = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            tables = page.extract_tables()
            if tables:
                all_tables.extend(tables)
            elif DEBUG:
                print(f"[debug] pagina {i+1} sem tabelas encontradas")

    return all_tables


def extract_text_lines(pdf_path: str) -> list[str]:
    """
    Extrai texto do PDF e retorna como lista de linhas limpas.
    """
    text = extract_text_from_pdf(pdf_path)
    lines = []
    for line in text.split("\n"):
        line = line.strip()
        if line:
            lines.append(line)
    return lines


# debug flag local
DEBUG = os.environ.get("PDFPARSER_DEBUG", "0") == "1"
