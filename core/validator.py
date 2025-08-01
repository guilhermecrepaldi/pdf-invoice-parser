"""Validador de campos de notas fiscais"""

import re
from datetime import datetime


def validate_invoice(invoice: dict) -> dict:
    """
    Valida campos de uma nota fiscal parseada.
    Retorna dict com:
    - 'valid': bool
    - 'errors': lista de erros
    - 'warnings': lista de avisos
    - 'field_status': dict com status de cada campo
    """
    result = {
        "valid": True,
        "errors": [],
        "warnings": [],
        "field_status": {},
    }

    if not invoice:
        result["valid"] = False
        result["errors"].append("Nota fiscal vazia ou None")
        return result

    modelo = invoice.get("modelo", "?")

    # Campos comuns
    _check_required(result, invoice, "chave_acesso", "Chave de acesso")
    _check_required(result, invoice, "numero", "Numero")
    _check_required(result, invoice, "serie", "Serie")
    _check_required(result, invoice, "emissao", "Data de emissao")
    _check_required(result, invoice, "emitente_nome", "Nome do emitente")
    _check_required(result, invoice, "emitente_cnpj", "CNPJ do emitente")
    _check_required(result, invoice, "valor_total", "Valor total")

    if modelo == "55":
        _check_required(result, invoice, "destinatario_nome", "Nome do destinatario")
        _check_required(result, invoice, "destinatario_cnpj", "CNPJ do destinatario")
        _check_required(result, invoice, "icms_total", "Valor ICMS")

    if modelo == "65":
        if "itens" in invoice and not invoice["itens"]:
            result["warnings"].append("Lista de itens vazia")

    # Validacoes especificas
    chave = invoice.get("chave_acesso")
    if chave:
        if not re.match(r"^\d{44}$", chave):
            result["errors"].append(
                f"Chave de acesso invalida: {chave} (deve ter 44 digitos)"
            )
            result["field_status"]["chave_acesso"] = "invalido"
        else:
            # valida digito verificador (mod 11 simples)
            if not _validar_dv_chave(chave):
                result["warnings"].append(
                    f"Digito verificador da chave pode estar incorreto"
                )

    # CNPJ
    cnpj = invoice.get("emitente_cnpj")
    if cnpj and not _validar_cnpj(cnpj):
        result["warnings"].append(f"CNPJ do emitente parece invalido: {cnpj}")

    # Data
    emissao = invoice.get("emissao")
    if emissao:
        parsed = _parse_date(emissao)
        if parsed:
            # valida se nao eh data futura
            if parsed > datetime.now():
                result["warnings"].append("Data de emissao no futuro")
        else:
            result["warnings"].append(f"Data de emissao nao reconhecida: {emissao}")

    # Valor total positivo
    val = invoice.get("valor_total")
    if val is not None:
        try:
            if float(val) <= 0:
                result["warnings"].append("Valor total menor ou igual a zero")
        except (ValueError, TypeError):
            result["warnings"].append(f"Valor total nao numerico: {val}")

    result["valid"] = len(result["errors"]) == 0
    return result


def _check_required(result: dict, invoice: dict, field: str, label: str):
    """Verifica se campo obrigatorio esta presente e nao vazio."""
    val = invoice.get(field)
    if val is None or (isinstance(val, str) and not val.strip()):
        result["errors"].append(f"Campo obrigatorio ausente: {label}")
        result["field_status"][field] = "ausente"
    elif isinstance(val, str) and len(val.strip()) < 3:
        result["warnings"].append(f"Campo parece incompleto: {label}")
        result["field_status"][field] = "incompleto"
    else:
        result["field_status"][field] = "ok"


def _validar_cnpj(cnpj: str) -> bool:
    """Validacao basica de CNPJ (digitos verificadores)."""
    # Remove mascara
    digits = re.sub(r"\D", "", cnpj)
    if len(digits) != 14:
        return False
    if digits == digits[0] * 14:
        return False

    # Calculo do primeiro digito verificador
    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma = sum(int(digits[i]) * pesos1[i] for i in range(12))
    resto = soma % 11
    dv1 = 0 if resto < 2 else 11 - resto
    if int(digits[12]) != dv1:
        return False

    # Segundo digito
    pesos2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma = sum(int(digits[i]) * pesos2[i] for i in range(13))
    resto = soma % 11
    dv2 = 0 if resto < 2 else 11 - resto
    return int(digits[13]) == dv2


def _validar_dv_chave(chave: str) -> bool:
    """Valida digito verificador da chave de 44 digitos (mod 11)."""
    if len(chave) != 44:
        return False
    # Pega os 43 primeiros digitos e calcula DV
    base = chave[:43]
    dv_informado = int(chave[43])

    peso = 2
    soma = 0
    for digito in reversed(base):
        soma += int(digito) * peso
        peso += 1
        if peso > 9:
            peso = 2

    resto = soma % 11
    dv_calculado = 0 if resto < 2 else 11 - resto
    return dv_calculado == dv_informado


def _parse_date(date_str: str) -> datetime | None:
    """Tenta parsear data em varios formatos."""
    from config import DATE_FORMATS
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(date_str.strip(), fmt)
        except (ValueError, AttributeError):
            continue
    return None
