"""Exportador de dados de notas fiscais para JSON, CSV e tabela"""

import json
import csv
import os
from collections import OrderedDict


def export_json(invoice: dict, output_path: str, pretty: bool = True) -> str:
    """
    Exporta nota fiscal para JSON.
    Retorna caminho do arquivo.
    """
    # Converte OrderedDicts para dicts
    data = _serialize(invoice)

    with open(output_path, "w", encoding="utf-8") as f:
        if pretty:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)
        else:
            json.dump(data, f, ensure_ascii=False, default=str)

    return os.path.abspath(output_path)


def export_csv(invoice: dict, output_path: str) -> str:
    """
    Exporta nota fiscal para CSV (chave:valor + itens em separado).
    Retorna caminho do arquivo.
    """
    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)

        # Cabeçalhos principais
        writer.writerow(["campo", "valor"])
        for key, val in invoice.items():
            if key == "itens":
                continue
            writer.writerow([key, str(val)])

        # Itens
        itens = invoice.get("itens", [])
        if itens:
            writer.writerow([])
            writer.writerow(["--- ITENS ---"])
            # Pega cabecalhos do primeiro item
            headers = list(itens[0].keys())
            writer.writerow(headers)
            for item in itens:
                writer.writerow([item.get(h, "") for h in headers])

    return os.path.abspath(output_path)


def export_table(invoice: dict) -> str:
    """
    Gera representacao em tabela usando tabulate.
    Retorna string formatada.
    """
    try:
        from tabulate import tabulate
    except ImportError:
        return "[tabulate nao instalado]"

    lines = []

    # Metadados principais
    meta_rows = []
    for key, val in invoice.items():
        if key == "itens":
            continue
        meta_rows.append([key, str(val)])

    if meta_rows:
        lines.append("=== DADOS DA NOTA ===")
        lines.append(tabulate(meta_rows, headers=["Campo", "Valor"], tablefmt="grid"))
        lines.append("")

    # Itens
    itens = invoice.get("itens", [])
    if itens:
        lines.append("=== ITENS ===")
        item_rows = []
        for item in itens:
            item_rows.append([
                item.get("codigo", ""),
                item.get("descricao", ""),
                item.get("quantidade", ""),
                item.get("valor_unitario", ""),
                item.get("valor_total", ""),
            ])
        lines.append(
            tabulate(
                item_rows,
                headers=["Codigo", "Descricao", "Qtd", "Vl Unit", "Vl Total"],
                tablefmt="grid",
            )
        )

    return "\n".join(lines)


def _serialize(obj):
    """Converte OrderedDicts e tipos nao-serializaveis."""
    if isinstance(obj, OrderedDict):
        return {k: _serialize(v) for k, v in obj.items()}
    if isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_serialize(v) for v in obj]
    return obj
