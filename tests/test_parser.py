#!/usr/bin/env python3
"""Testes unitarios do pdf-invoice-parser"""

import sys
import os
import unittest
import tempfile
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from core.parser_nfe import parse_nfe
from core.parser_nfce import parse_nfce
from core.validator import validate_invoice
from core.exporter import export_json, export_csv, export_table


class TestParserNFE(unittest.TestCase):
    """Testes do parser de NFe (modelo 55)"""

    def setUp(self):
        self.sample_text = """NFe - Nota Fiscal Eletronica
        Chave de acesso: 35200511122233344455566677788899900012345678901234
        Numero: 123456  Serie: 1
        Emissao: 15/08/2025 14:30:00
        Emitente: Tech Solutions Ltda
        CNPJ: 11.222.333/0001-44
        Destinatario: Distribuidora Nacional SA
        CNPJ: 55.666.777/0001-88
        Valor Total Nota: R$ 81.200,00
        Valor ICMS: R$ 11.700,00
        Natureza da Operacao: Venda de Mercadoria
        Base de Calculo ICMS: 65.000,00
        """

    def test_parse_nfe_basic(self):
        result = parse_nfe(self.sample_text)
        self.assertIsNotNone(result)
        self.assertEqual(result["modelo"], "55")
        self.assertEqual(result["tipo"], "NFe")
        self.assertEqual(result["numero"], "123456")
        self.assertEqual(result["serie"], "1")
        self.assertIsNotNone(result["chave_acesso"])

    def test_parse_nfe_chave(self):
        result = parse_nfe(self.sample_text)
        self.assertEqual(
            result["chave_acesso"],
            "35200511122233344455566677788899900012345678901234",
        )

    def test_parse_nfe_emitente(self):
        result = parse_nfe(self.sample_text)
        self.assertIn("Tech Solutions", result["emitente_nome"])
        self.assertEqual(result["emitente_cnpj"], "11.222.333/0001-44")

    def test_parse_nfe_valor(self):
        result = parse_nfe(self.sample_text)
        self.assertAlmostEqual(result["valor_total"], 81200.00, places=1)

    def test_parse_nfe_icms(self):
        result = parse_nfe(self.sample_text)
        self.assertAlmostEqual(result["icms_total"], 11700.00, places=1)

    def test_parse_nfe_empty(self):
        self.assertIsNone(parse_nfe(""))
        self.assertIsNone(parse_nfe("   "))
        self.assertIsNone(parse_nfe("texto sem chave nem nfe keyword"))

    def test_parse_nfe_itens(self):
        text = self.sample_text + """
        001     Notebook Dell              10   4.500,00  45.000,00
        002     Monitor LG                 15   1.200,00  18.000,00
        """
        result = parse_nfe(text)
        self.assertTrue(len(result.get("itens", [])) >= 2)


class TestParserNFCE(unittest.TestCase):
    """Testes do parser de NFCe (modelo 65)"""

    def setUp(self):
        self.sample_text = """NFCe - Nota Fiscal de Consumidor Eletronica
        Numero: 987654  Serie: 4
        Data: 20/08/2025 15:30:00
        Estabelecimento: Supermercado Bom Preco Ltda
        CNPJ: 11.222.333/0001-44
        Consumidor: 123.456.789-00
        Total: R$ 267,90
        Desconto: R$ 5,00
        Pagamento: Cartao Debito
        Troco: R$ 32,10
        Chave de acesso: 35200511122233344455566677788899900098765432109
        """

    def test_parse_nfce_basic(self):
        result = parse_nfce(self.sample_text)
        self.assertIsNotNone(result)
        self.assertEqual(result["modelo"], "65")
        self.assertEqual(result["tipo"], "NFCe")
        self.assertEqual(result["numero"], "987654")

    def test_parse_nfce_valor(self):
        result = parse_nfce(self.sample_text)
        self.assertAlmostEqual(result["valor_total"], 267.90, places=1)

    def test_parse_nfce_desconto(self):
        result = parse_nfce(self.sample_text)
        self.assertAlmostEqual(result["desconto"], 5.00, places=1)

    def test_parse_nfce_empty(self):
        self.assertIsNone(parse_nfce(""))
        self.assertIsNone(parse_nfce("texto qualquer"))

    def test_parse_nfce_itens(self):
        text = self.sample_text + """
        001    Arroz 5kg         2    25,90   51,80
        002    Feijao 1kg        3     8,50   25,50
        """
        result = parse_nfce(text)
        self.assertTrue(len(result.get("itens", [])) >= 2)


class TestValidator(unittest.TestCase):
    """Testes do validador"""

    def test_validate_valid_nfe(self):
        invoice = {
            "modelo": "55",
            "chave_acesso": "35200511122233344455566677788899900012345678901234",
            "numero": "123456",
            "serie": "1",
            "emissao": "15/08/2025",
            "emitente_nome": "Empresa Teste",
            "emitente_cnpj": "11.222.333/0001-44",
            "destinatario_nome": "Cliente Teste",
            "destinatario_cnpj": "55.666.777/0001-88",
            "valor_total": 1000.00,
            "icms_total": 180.00,
        }
        result = validate_invoice(invoice)
        # pode ter warnings de CNPJ/DV mas nao erros
        self.assertTrue(result["valid"])

    def test_validate_empty(self):
        result = validate_invoice({})
        self.assertFalse(result["valid"])

    def test_validate_none(self):
        result = validate_invoice(None)
        self.assertFalse(result["valid"])

    def test_validate_missing_fields(self):
        invoice = {"modelo": "55", "numero": "123"}
        result = validate_invoice(invoice)
        self.assertFalse(result["valid"])
        self.assertTrue(len(result["errors"]) > 0)


class TestExporter(unittest.TestCase):
    """Testes dos exportadores"""

    def setUp(self):
        self.invoice = {
            "modelo": "55",
            "tipo": "NFe",
            "numero": "123456",
            "serie": "1",
            "valor_total": 1000.00,
            "emitente_nome": "Empresa Teste",
            "itens": [
                {"codigo": "001", "descricao": "Prod A", "quantidade": "2",
                 "valor_unitario": "50,00", "valor_total": "100,00"}
            ],
        }
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_export_json(self):
        out = os.path.join(self.tmpdir, "test.json")
        path = export_json(self.invoice, out)
        self.assertTrue(os.path.exists(path))
        with open(path, "r") as f:
            data = json.load(f)
        self.assertEqual(data["numero"], "123456")
        self.assertEqual(len(data["itens"]), 1)

    def test_export_csv(self):
        out = os.path.join(self.tmpdir, "test.csv")
        path = export_csv(self.invoice, out)
        self.assertTrue(os.path.exists(path))
        with open(path, "r") as f:
            content = f.read()
        self.assertIn("campo", content)
        self.assertIn("valor", content)

    def test_export_table(self):
        table = export_table(self.invoice)
        self.assertIn("DADOS DA NOTA", table)
        self.assertIn("ITENS", table)


class TestDetectModelo(unittest.TestCase):
    """Testes de deteccao de modelo"""

    def test_detect_nfe(self):
        from main import detect_modelo
        text = "NFe - Nota Fiscal Eletronica\nEmitente: Teste\nICMS: 100,00\nDestinatario: Cliente"
        self.assertEqual(detect_modelo(text), "55")

    def test_detect_nfce(self):
        from main import detect_modelo
        text = "NFCe - Nota Fiscal de Consumidor\nPagamento: Dinheiro\nTroco: 10,00"
        self.assertEqual(detect_modelo(text), "65")

    def test_detect_unknown(self):
        from main import detect_modelo
        self.assertIsNone(detect_modelo("texto aleatorio sem nada"))


if __name__ == "__main__":
    unittest.main()
