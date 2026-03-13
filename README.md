# Teste Técnico - IBGE Municípios

Script em Python que:

- lê um input.csv com municípios
- consulta API do IBGE
- faz matching aproximado para corrigir erros de digitação
- gera resultado.csv
- calcula estatísticas
- envia resultados para API de correção

## Como rodar

pip install requests pandas unidecode rapidfuzz

Editar ACCESS_TOKEN no main.py

python main.py

## Decisões técnicas

- RapidFuzz usado para matching de municípios com erros de digitação.
- Unidecode utilizado para normalização de acentos.
- Pandas para manipulação eficiente de CSV.
- Todos os municípios do IBGE são carregados em memória para reduzir chamadas à API.