# pdf-invoice-parser

Parser de notas fiscais brasileiras em PDF (NFe modelo 55 e NFCe modelo 65).

## Funcionalidades

- **Extração de texto**: via pdfplumber
- **Parser NFe (modelo 55)**: chave de acesso, emitente, destinatário, valores, ICMS, itens
- **Parser NFCe (modelo 65)**: chave, emitente, consumidor, descontos, pagamento, troco
- **Validação**: campos obrigatórios, CNPJ, dígito verificador da chave
- **Exportação**: JSON, CSV, tabela formatada (tabulate)
- **Detecção automática** de modelo (NFe vs NFCe)

## Instalação

```bash
git clone https://github.com/guilhermecrepaldi/pdf-invoice-parser.git
cd pdf-invoice-parser
pip install -r requirements.txt
```

## Uso

```bash
# Básico: extrair dados de uma NFe para JSON
python main.py --input nota-fiscal.pdf --output dados

# Exportar para CSV
python main.py --input nota.pdf --format csv --output dados

# Validar campos automaticamente
python main.py --input nota.pdf --validate

# Forçar modelo específico
python main.py --input cupom.pdf --modelo 65 --format all

# Modo debug
python main.py --input nota.pdf --format table --debug
```

## Estrutura

```
pdf-invoice-parser/
├── main.py               # CLI entry point
├── config.py             # Configurações
├── core/
│   ├── extractor.py      # Extração de texto/tabelas do PDF
│   ├── parser_nfe.py     # Parser NFe (modelo 55)
│   ├── parser_nfce.py    # Parser NFCe (modelo 65)
│   ├── validator.py      # Validação de campos
│   └── exporter.py       # Exportação JSON/CSV/tabela
├── samples/
│   ├── nfe_sample.txt    # Dados simulados de NFe
│   └── nfce_sample.txt   # Dados simulados de NFCe
├── tests/
│   └── test_parser.py    # Testes unitários
└── README.md
```

## Exemplo

```bash
$ python main.py --input samples/nfe_sample.txt --format table --validate
JSON exportado: samples/nfe_sample.json
✅ Validacao: OK

=== DADOS DA NOTA ===
+---------------------+----------------------------------------------------+
| Campo               | Valor                                              |
+=====================+====================================================+
| modelo              | 55                                                 |
| tipo                | NFe                                                |
| chave_acesso        | 35200511122233344455566677788899900012345678901234 |
| numero              | 123456                                             |
| serie               | 1                                                  |
| emissao             | 15/08/2025 14:30:00                                |
| emitente_nome       | Tech Solutions Comercio de Eletronicos Ltda        |
| emitente_cnpj       | 11.222.333/0001-44                                 |
| destinatario_nome   | Distribuidora Nacional de Componentes SA           |
| destinatario_cnpj   | 55.666.777/0001-88                                 |
| valor_total         | 81200.0                                            |
| icms_total          | 11700.0                                            |
| natureza_operacao   | Venda de Mercadoria                                |
| base_calculo_icms   | 65000.0                                            |
+---------------------+----------------------------------------------------+

=== ITENS ===
+----------+-------------------------+-------+------------+------------+
| Codigo   | Descricao               | Qtd   | Vl Unit    | Vl Total   |
+==========+=========================+=======+============+============+
| 001      | Notebook Dell Inspiron  | 10    | 4.500,00   | 45.000,00  |
| 002      | Monitor LG 27           | 15    | 1.200,00   | 18.000,00  |
| 003      | Teclado Mecanico        | 30    | 250,00     | 7.500,00   |
| 004      | Mouse Sem Fio           | 50    | 80,00      | 4.000,00   |
| 005      | Webcam HD               | 20    | 350,00     | 7.000,00   |
+----------+-------------------------+-------+------------+------------+
```

## TODO

- [ ] Suporte a XML (NFe original) além de PDF
- [ ] Parser de NFS-e (nota de serviço)
- [ ] Extração de QR Code de NFCe
- [ ] Interface web simples (Streamlit)
- [ ] Lote de processamento (múltiplos PDFs)
