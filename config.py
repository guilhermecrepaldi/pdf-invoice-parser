"""Configuracoes do pdf-invoice-parser"""

import os

# Campos obrigatorios por modelo
NFE_REQUIRED_FIELDS = [
    "chave_acesso", "numero", "serie", "emissao", "emitente_nome",
    "emitente_cnpj", "destinatario_nome", "destinatario_cnpj",
    "valor_total", "icms_total",
]

NFCE_REQUIRED_FIELDS = [
    "chave_acesso", "numero", "serie", "emissao", "emitente_nome",
    "emitente_cnpj", "valor_total", "itens",
]

# Formatos de data
DATE_FORMATS = [
    "%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y",
    "%d/%m/%Y %H:%M:%S", "%Y-%m-%dT%H:%M:%S",
]

# Regex para chave de acesso NFe (44 digitos)
CHAVE_NFE_PAT = r"\b\d{44}\b"

# Regex para CNPJ
CNPJ_PAT = r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b"

# Valor padrao para debug
DEBUG = os.environ.get("PDFPARSER_DEBUG", "0") == "1"

# Formatos de saida suportados
OUTPUT_FORMATS = ["json", "csv", "table", "all"]
