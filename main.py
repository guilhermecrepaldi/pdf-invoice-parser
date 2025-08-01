#!/usr/bin/env python3
"""CLI entry point do pdf-invoice-parser"""

import sys
import os
import argparse

from core.extractor import extract_text_from_pdf, extract_text_lines
from core.parser_nfe import parse_nfe
from core.parser_nfce import parse_nfce
from core.validator import validate_invoice
from core.exporter import export_json, export_csv, export_table


def detect_modelo(text: str) -> str | None:
    """
    Detecta o modelo da nota fiscal baseado no texto extraido.
    Retorna '55' (NFe), '65' (NFCe) ou None.
    """
    import re
    if re.search(r"(NFCe|NFC-e|Nota\s*Fiscal\s*de\s*Consumidor)", text, re.IGNORECASE):
        return "65"
    if re.search(r"(NFe|NF-e|Nota\s*Fiscal\s*Eletr[ôo]nica)", text, re.IGNORECASE):
        return "55"
    # fallback: tenta por heuristica de campos
    if "ICMS" in text and "Destinatario" in text:
        return "55"
    if "Troco" in text or "Pagamento" in text:
        return "65"
    return None


def main():
    parser = argparse.ArgumentParser(
        description="pdf-invoice-parser — Parser de notas fiscais brasileiras em PDF"
    )
    parser.add_argument("--input", "-i", required=True,
                        help="Arquivo PDF de entrada (.pdf)")
    parser.add_argument("--output", "-o", default=None,
                        help="Arquivo de saida (sem extensao; gera .json ou .csv)")
    parser.add_argument("--format", "-f", choices=["json", "csv", "table", "all"],
                        default="json", help="Formato de saida (default: json)")
    parser.add_argument("--validate", action="store_true",
                        help="Validar campos apos o parse")
    parser.add_argument("--modelo", choices=["55", "65", "auto"],
                        default="auto",
                        help="Modelo da nota: 55 (NFe), 65 (NFCe), auto (default)")
    parser.add_argument("--debug", "-d", action="store_true",
                        help="Modo debug com saida detalhada")
    parser.add_argument("--pretty", action="store_true", default=True,
                        help="JSON pretty-print (default: True)")

    args = parser.parse_args()

    if args.debug:
        os.environ["PDFPARSER_DEBUG"] = "1"
        print("[pdf-invoice-parser] Debug mode ON", file=sys.stderr)

    input_path = args.input
    if not os.path.exists(input_path):
        print(f"Erro: arquivo nao encontrado: {input_path}", file=sys.stderr)
        sys.exit(1)

    # 1. Extrai texto do PDF
    if args.debug:
        print(f"[debug] Extraindo texto de: {input_path}", file=sys.stderr)

    try:
        text = extract_text_from_pdf(input_path)
    except ImportError as e:
        print(f"Erro: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Erro ao extrair texto do PDF: {e}", file=sys.stderr)
        sys.exit(1)

    if not text or len(text.strip()) < 20:
        print("Erro: PDF muito curto ou sem texto extraivel.", file=sys.stderr)
        sys.exit(1)

    if args.debug:
        print(f"[debug] Texto extraido: {len(text)} caracteres", file=sys.stderr)
        print(f"[debug] Primeiras 300 chars: {text[:300]}", file=sys.stderr)

    # 2. Detecta modelo
    modelo = args.modelo
    if modelo == "auto":
        modelo = detect_modelo(text)
        if not modelo:
            print(
                "Erro: nao foi possivel detectar o modelo da nota (NFe/NFCe). "
                "Use --modelo 55 ou --modelo 65.",
                file=sys.stderr,
            )
            sys.exit(1)
        if args.debug:
            print(f"[debug] Modelo detectado: {modelo}", file=sys.stderr)

    # 3. Parseia
    if modelo == "55":
        invoice = parse_nfe(text)
    else:
        invoice = parse_nfce(text)

    if not invoice:
        print("Erro: nao foi possivel extrair dados da nota fiscal.", file=sys.stderr)
        sys.exit(1)

    if args.debug:
        print(f"[debug] Dados extraidos: {len(invoice)} campos", file=sys.stderr)
        for k, v in invoice.items():
            if k != "itens":
                print(f"  {k}: {v}", file=sys.stderr)

    # 4. Validacao (opcional)
    if args.validate:
        validation = validate_invoice(invoice)
        if validation["valid"]:
            print("✅ Validacao: OK")
        else:
            print(f"❌ Validacao: {len(validation['errors'])} erro(s)")
            for err in validation["errors"]:
                print(f"   - {err}")
        if validation["warnings"]:
            for w in validation["warnings"]:
                print(f"   ⚠ {w}")

    # 5. Exporta
    output_base = args.output
    if not output_base:
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        output_base = os.path.join(os.path.dirname(input_path), base_name)

    fmt = args.format
    if fmt == "all":
        fmt = "json"  # json primeiro, depois csv

    if fmt == "json" or fmt == "all":
        out_path = output_base + ".json"
        export_json(invoice, out_path, pretty=args.pretty)
        print(f"JSON exportado: {out_path}")

    if fmt == "csv" or fmt == "all":
        out_path = output_base + ".csv"
        export_csv(invoice, out_path)
        print(f"CSV exportado: {out_path}")

    if fmt == "table" or fmt == "all":
        print()
        print(export_table(invoice))

    if fmt == "all":
        # exporta csv tambem
        csv_path = output_base + ".csv"
        export_csv(invoice, csv_path)
        print(f"CSV exportado: {csv_path}")


if __name__ == "__main__":
    main()
