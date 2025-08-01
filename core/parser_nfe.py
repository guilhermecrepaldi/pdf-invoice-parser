"""Parser de NFe (modelo 55) — Nota Fiscal Eletronica"""

import re
from datetime import datetime
from collections import OrderedDict

# Patterns pra campos comuns em DANFE/NFe
PATTERNS = {
    "chave_acesso": re.compile(r"\b(\d{44})\b"),
    "cnpj": re.compile(r"(\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2})"),
    "cpf": re.compile(r"(\d{3}\.\d{3}\.\d{3}-\d{2})"),
    "numero": re.compile(r"(?:N[úu]mero|N[°ºo]\.?)\s*:?\s*(\d+)", re.IGNORECASE),
    "serie": re.compile(r"(?:S[ée]rie|S[°ºo]\.?)\s*:?\s*(\d+)", re.IGNORECASE),
    "valor_total": re.compile(
        r"(?:Valor\s*(?:Total|Final|da\s*Nota)|Total\s*[áa]?\s*pagar)\s*:?\s*R?\$?\s*([\d.,]+)",
        re.IGNORECASE,
    ),
    "icms": re.compile(
        r"(?:ICMS|Valor\s*do\s*ICMS)\s*:?\s*R?\$?\s*([\d.,]+)",
        re.IGNORECASE,
    ),
    "emissao": re.compile(
        r"(?:Data\s*(?:de\s*)?[Ee]miss[ãa]o|Emiss[ãa]o)\s*:?\s*(\d{2}/\d{2}/\d{4}(?:\s*\d{2}:\d{2}:\d{2})?)",
        re.IGNORECASE,
    ),
    "emitente_nome": re.compile(
        r"(?:Emitente|Fornecedor|Raz[ãa]o\s*Social)\s*:?\s*(.+?)(?:\s*CNPJ|\s*$)",
        re.IGNORECASE,
    ),
    "destinatario_nome": re.compile(
        r"(?:Destinat[áa]rio|Cliente|Tomador)\s*:?\s*(.+?)(?:\s*CNPJ|\s*CPF|\s*$)",
        re.IGNORECASE,
    ),
    "natureza_operacao": re.compile(
        r"(?:Natureza\s*da\s*Opera[çc][ãa]o|CFOP)\s*:?\s*(.+?)$",
        re.IGNORECASE,
    ),
    "base_calculo_icms": re.compile(
        r"(?:Base\s*de\s*C[áa]lculo\s*(?:do\s*)?ICMS|BC\s*ICMS)\s*:?\s*R?\$?\s*([\d.,]+)",
        re.IGNORECASE,
    ),
}

# Mapeamento de status de notas
STATUS_MAP = {
    "1": "Autorizada",
    "2": "Denegada",
    "3": "Cancelada",
    "4": "Inutilizada",
    "5": "DPEC",
}


def parse_nfe(text: str) -> dict | None:
    """
    Parseia texto extraido de DANFE/NFe (modelo 55).
    Retorna dict estruturado ou None se nao identificar como NFe.
    """
    if not text or len(text.strip()) < 50:
        return None

    # heuristica: precisa ter chave de 44 digitos ou palavras-chave NFe
    has_chave = bool(PATTERNS["chave_acesso"].search(text))
    has_nfe_keyword = bool(
        re.search(r"(NFe|NF-e|Nota\s*Fiscal\s*Eletr[ôo]nica)", text, re.IGNORECASE)
    )
    if not (has_chave or has_nfe_keyword):
        return None

    result = OrderedDict()
    result["modelo"] = "55"
    result["tipo"] = "NFe"

    # Chave de acesso
    m = PATTERNS["chave_acesso"].search(text)
    result["chave_acesso"] = m.group(1) if m else None

    # CNPJ/CPF do emitente
    m = PATTERNS["cnpj"].search(text)
    result["emitente_cnpj"] = m.group(1) if m else None

    # Numero
    m = PATTERNS["numero"].search(text)
    result["numero"] = m.group(1) if m else None

    # Serie
    m = PATTERNS["serie"].search(text)
    result["serie"] = m.group(1) if m else None

    # Data de emissao
    m = PATTERNS["emissao"].search(text)
    result["emissao"] = m.group(1).strip() if m else None

    # Nome do emitente
    m = PATTERNS["emitente_nome"].search(text)
    result["emitente_nome"] = m.group(1).strip() if m else None

    # Nome do destinatario
    m = PATTERNS["destinatario_nome"].search(text)
    result["destinatario_nome"] = m.group(1).strip() if m else None

    # CNPJ do destinatario (segundo CNPJ encontrado)
    cnpjs = PATTERNS["cnpj"].findall(text)
    if len(cnpjs) > 1:
        result["destinatario_cnpj"] = cnpjs[1]
    else:
        # tenta CPF
        m = PATTERNS["cpf"].search(text)
        result["destinatario_cnpj"] = m.group(1) if m else None

    # Valor total
    m = PATTERNS["valor_total"].search(text)
    if m:
        raw = m.group(1).replace(".", "").replace(",", ".")
        try:
            result["valor_total"] = float(raw)
        except ValueError:
            result["valor_total"] = raw
    else:
        result["valor_total"] = None

    # ICMS
    m = PATTERNS["icms"].search(text)
    if m:
        raw = m.group(1).replace(".", "").replace(",", ".")
        try:
            result["icms_total"] = float(raw)
        except ValueError:
            result["icms_total"] = raw
    else:
        result["icms_total"] = None

    # Natureza da operacao
    m = PATTERNS["natureza_operacao"].search(text)
    result["natureza_operacao"] = m.group(1).strip() if m else None

    # Base de calculo ICMS
    m = PATTERNS["base_calculo_icms"].search(text)
    if m:
        raw = m.group(1).replace(".", "").replace(",", ".")
        try:
            result["base_calculo_icms"] = float(raw)
        except ValueError:
            result["base_calculo_icms"] = raw
    else:
        result["base_calculo_icms"] = None

    # Tenta extrair itens (linhas com codigo, descricao, qtd, valor)
    result["itens"] = _extract_items_nfe(text)

    return dict(result)


def _extract_items_nfe(text: str) -> list[dict]:
    """
    Tenta extrair itens da nota fiscal.
    Heuristica: linhas contendo padrao de descricao + quantidade + valor.
    """
    items = []
    lines = text.split("\n")

    # procura cabecalho de itens
    in_items = False
    for i, line in enumerate(lines):
        line_stripped = line.strip()

        # detecta inicio da tabela de itens
        if re.search(r"(C[óo]digo|Descri[çc][ãa]o|Item|Produto)", line_stripped, re.IGNORECASE):
            if any(kw in line_stripped.lower() for kw in ["qtd", "quant", "vl", "valor", "unit"]):
                in_items = True
                continue

        if not in_items:
            continue

        # detecta fim da tabela
        if re.search(
            r"(Total|Frete|Seguro|Desconto|ICMS|Base\s*de\s*C[áa]lculo)",
            line_stripped,
            re.IGNORECASE,
        ):
            break

        # tenta parsear linha de item
        item = _parse_item_line(line_stripped)
        if item:
            items.append(item)

    return items


def _parse_item_line(line: str) -> dict | None:
    """
    Tenta parsear uma linha de item.
    Exemplos: '001  Produto X       10  25,90  259,00'
              'COD123  Item Y       2   150,00  300,00'
    """
    if not line or len(line) < 10:
        return None

    # procura padrao: codigo + descricao + qtd + vl_unit + vl_total
    pat = re.compile(
        r"(\S+)\s+(.+?)\s+([\d.,]+)\s+([\d.,]+)\s+([\d.,]+)$"
    )
    m = pat.match(line)
    if not m:
        return None

    return {
        "codigo": m.group(1),
        "descricao": m.group(2).strip(),
        "quantidade": m.group(3),
        "valor_unitario": m.group(4),
        "valor_total": m.group(5),
    }


# debug
# if __name__ == "__main__":
#     sample = """NFe - Nota Fiscal Eletronica
#     Numero: 12345  Serie: 1  Emissao: 15/08/2025
#     Emitente: Empresa Exemplo Ltda  CNPJ: 11.222.333/0001-44
#     Destinatario: Cliente Teste SA  CNPJ: 55.666.777/0001-88
#     Valor Total: R$ 1.250,00
#     ICMS: R$ 225,00
#     35200511122233344455566677788899900012345678901234
#     """
#     print(parse_nfe(sample))
