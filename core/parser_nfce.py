"""Parser de NFCe (modelo 65) — Nota Fiscal de Consumidor Eletronica"""

import re
from collections import OrderedDict

# Patterns especificos de NFCe (geralmente mais simples que NFe)
PATTERNS = {
    "chave_acesso": re.compile(r"\b(\d{44})\b"),
    "cnpj": re.compile(r"(\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2})"),
    "cpf": re.compile(r"(\d{3}\.\d{3}\.\d{3}-\d{2})"),
    "numero": re.compile(r"(?:N[úu]mero|NFCe\s*n[°º]?)\s*:?\s*(\d+)", re.IGNORECASE),
    "serie": re.compile(r"(?:S[ée]rie)\s*:?\s*(\d+)", re.IGNORECASE),
    "valor_total": re.compile(
        r"(?:Valor\s*(?:Total|Final|a\s*pagar)|Total)\s*:?\s*R?\$?\s*([\d.,]+)",
        re.IGNORECASE,
    ),
    "emissao": re.compile(
        r"(?:Data|Emiss[ãa]o)\s*:?\s*(\d{2}/\d{2}/\d{4}(?:\s*\d{2}:\d{2}:\d{2})?)",
        re.IGNORECASE,
    ),
    "emitente_nome": re.compile(
        r"(?:Emitente|Estabelecimento|Raz[ãa]o\s*Social)\s*:?\s*(.+?)(?:\s*CNPJ|\s*$)",
        re.IGNORECASE,
    ),
    "consumidor_nome": re.compile(
        r"(?:Consumidor|Cliente|CPF/CNPJ\s*do\s*Consumidor)\s*:?\s*(.*?)$",
        re.IGNORECASE,
    ),
    "troco": re.compile(
        r"(?:Troco|Valor\s*recebido)\s*:?\s*R?\$?\s*([\d.,]+)",
        re.IGNORECASE,
    ),
    "desconto": re.compile(
        r"(?:Desconto|Desc.)\s*:?\s*R?\$?\s*([\d.,]+)",
        re.IGNORECASE,
    ),
    "forma_pagamento": re.compile(
        r"(?:Forma\s*(?:de\s*)?(?:Pagamento|Pgto)|Pagamento)\s*:?\s*(.+?)$",
        re.IGNORECASE,
    ),
}


def parse_nfce(text: str) -> dict | None:
    """
    Parseia texto extraido de DANFE NFCe (modelo 65).
    Retorna dict estruturado ou None se nao identificar como NFCe.
    """
    if not text or len(text.strip()) < 30:
        return None

    # heuristica: precisa ter chave de 44 digitos ou palavras-chave NFCe
    has_chave = bool(PATTERNS["chave_acesso"].search(text))
    has_nfce_keyword = bool(
        re.search(r"(NFCe|NFC-e|Nota\s*Fiscal\s*de\s*Consumidor)", text, re.IGNORECASE)
    )
    if not (has_chave or has_nfce_keyword):
        return None

    result = OrderedDict()
    result["modelo"] = "65"
    result["tipo"] = "NFCe"

    # Chave de acesso
    m = PATTERNS["chave_acesso"].search(text)
    result["chave_acesso"] = m.group(1) if m else None

    # CNPJ do emitente
    m = PATTERNS["cnpj"].search(text)
    result["emitente_cnpj"] = m.group(1) if m else None

    # Numero
    m = PATTERNS["numero"].search(text)
    result["numero"] = m.group(1) if m else None

    # Serie
    m = PATTERNS["serie"].search(text)
    result["serie"] = m.group(1) if m else None

    # Emissao
    m = PATTERNS["emissao"].search(text)
    result["emissao"] = m.group(1).strip() if m else None

    # Nome do emitente
    m = PATTERNS["emitente_nome"].search(text)
    result["emitente_nome"] = m.group(1).strip() if m else None

    # Consumidor (se existir)
    m = PATTERNS["consumidor_nome"].search(text)
    result["consumidor"] = m.group(1).strip() if m else None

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

    # Desconto
    m = PATTERNS["desconto"].search(text)
    if m:
        raw = m.group(1).replace(".", "").replace(",", ".")
        try:
            result["desconto"] = float(raw)
        except ValueError:
            result["desconto"] = raw
    else:
        result["desconto"] = 0.0

    # Forma de pagamento
    m = PATTERNS["forma_pagamento"].search(text)
    result["forma_pagamento"] = m.group(1).strip() if m else None

    # Troco
    m = PATTERNS["troco"].search(text)
    if m:
        raw = m.group(1).replace(".", "").replace(",", ".")
        try:
            result["troco"] = float(raw)
        except ValueError:
            result["troco"] = raw
    else:
        result["troco"] = 0.0

    # Itens (NFCe geralmente tem lista de itens simples)
    result["itens"] = _extract_items_nfce(text)

    # Tenta extrair CPF/CNPJ do consumidor (segundo documento encontrado)
    cnpjs = PATTERNS["cnpj"].findall(text)
    cpfs = PATTERNS["cpf"].findall(text)
    if len(cnpjs) > 1:
        result["consumidor_documento"] = cnpjs[1]
    elif cpfs:
        result["consumidor_documento"] = cpfs[0]
    else:
        result["consumidor_documento"] = None

    return dict(result)


def _extract_items_nfce(text: str) -> list[dict]:
    """
    Extrai itens de NFCe.
    Formato tipico: 'COD DESC QTD UN VL UNIT VL TOTAL'
    """
    items = []
    lines = text.split("\n")

    in_items = False
    for i, line in enumerate(lines):
        ls = line.strip()
        if not ls:
            continue

        # Cabecalho
        if re.search(r"(Item|C[óo]digo|Produto|Descri[çc][ãa]o)", ls, re.IGNORECASE) and \
           re.search(r"(QTD|Quant|Valor|VL|R\$)", ls, re.IGNORECASE):
            in_items = True
            continue

        if not in_items:
            continue

        # Fim da lista de itens
        if re.search(r"(Total|Subtotal|Desconto|Pagamento|Troco)", ls, re.IGNORECASE):
            break

        # Tenta parsear
        item = _parse_nfce_item_line(ls)
        if item:
            items.append(item)

    return items


def _parse_nfce_item_line(line: str) -> dict | None:
    """
    Tenta parsear linha de item de NFCe.
    Formatos comuns:
      '001 PRODUTO A  2  10,50  21,00'
      '1  Produto Teste  1  5,00  5,00'
    """
    if len(line) < 8:
        return None

    # Tenta capturar: codigo, descricao, qtd, vl_unit, vl_total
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
#     sample = """NFCe - Nota Fiscal de Consumidor Eletronica
#     Numero: 98765  Serie: 4  Data: 20/08/2025 15:30:00
#     Estabelecimento: Loja do Povo Ltda  CNPJ: 11.222.333/0001-44
#     Consumidor: 123.456.789-00
#     Item  Cod  Descricao          Qtd  Vl Unit  Vl Total
#     001  123  Arroz 5kg           2    25,90    51,80
#     002  456  Feijao 1kg          3    8,50     25,50
#     Total: R$ 77,30
#     Pagamento: Cartao Debito  R$ 77,30
#     """
#     print(parse_nfce(sample))
