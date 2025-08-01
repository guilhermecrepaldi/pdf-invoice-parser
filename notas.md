# notas.md — pdf-invoice-parser

## Decisoes de design

- Separação clara entre extração (extractor.py) e parsing (parser_nfe.py, parser_nfce.py)
- pdfplumber como dependência única para PDF; tabulate para output formatado
- NFe usa regex para campos-chave; NFCe usa padrão similar mas adaptado ao formato de cupom
- Validador calcula dígitos verificadores de CNPJ e chave de acesso (módulo 11)
- CLI tenta detectar modelo automaticamente (NFe vs NFCe) via palavras-chave

## Limitações conhecidas

- Parser depende da qualidade da extração de texto do pdfplumber (PDFs escaneados não funcionam)
- Itens são extraídos por heurística de linhas — pode falhar em layouts muito diferentes
- Não suporta NFe em XML (apenas PDF/DANFE)
- Validação de CNPJ e chave é funcional mas não substitui validação oficial da SEFAZ

## Testando sem PDF real

Os samples/ são arquivos .txt com dados simulados — o CLI aceita qualquer arquivo texto como "PDF"
via --input (o extrator tenta processar, mas pdfplumber só lê PDFs reais).

Para testar o parsing sem pdfplumber, os testes unitários chamam diretamente
parse_nfe() e parse_nfce() com strings, sem passar pelo extrator.

## Melhorias futuras

- fallback para PyMuPDF (fitz) quando pdfplumber falhar
- cache de extração (evitar reprocessar PDF grande)
- suporte a lote: --dir para processar diretório de PDFs
- integração com API de validação SEFAZ
