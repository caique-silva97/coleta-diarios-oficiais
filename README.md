# Coleta de diários oficiais: Macapá (AP) e Fortaleza (CE)

- **Intervalo coletado:** 30/09/2026 a 28/11/2026
- **78 edições:** 39 de Macapá (5385 a 5423) e 39 de Fortaleza (18408 a 18446).
- **Formato: JSONL**, uma edição por linha: legível, com diff limpo no Git e sem dependências. Em dados/: edições, inventário (tudo o que a fonte listou, com destino) e resumo da coleta.
- **Tipos:** Fortaleza 18242s e Macapá 5223-A → suplemento (nos casos vistos, páginas acrescentadas à edição do dia). Nenhuma "extra" nas duas fontes; na janela, só edições normais. Outro formato faz a verificação falhar.

### Como rodar

Com Docker:

```
docker compose build
docker compose run --rm coleta coletar.py --inicio 2026-09-30 --fim 2026-11-28
docker compose run --rm coleta
```

Sem Docker: Python 3.10+ e Tesseract 5 com o idioma `por` no PATH; `pip install -r requirements.txt`, `python coletar.py ...` e `python verificar.py`.

A primeira coleta leva ~2 h (OCR); depois, minutos (cache em `pdfs/`). Reexecutar não duplica. O `verificar.py` lê só `dados/` e sai com código 1 se encontrar problema.

## Como cada fonte funciona:
- **MACAPÁ**: 
- Listagem Livewire (Laravel): o coletor repete o que o navegador faz (GET da página → token + snapshot → POST /livewire/update com changeYear/setMonth). Usa o token que o próprio site entrega;
- O filtro de datas do site exclui as duas pontas, e o total exibido é falso: busco por mês e corto as datas no Python.
- As abas de mês não agrupam pela data publicada: busco um mês de folga em cada ponta.
- PDFs escaneados → OCR (Tesseract). Há páginas deitadas: o OSD do Tesseract falhou; tento 90/270/180° e fico com a versão legível.

- **FORTALEZA**:
- API JSON paginada (POST /api/search), com totalItems confiável. Texto nativo, sem OCR.
- A API pede 5 s entre buscas para não exigir captcha; uso 6 s.
- A API só responde por IPv6 (o IPv4 aceita a conexão e não responde). O `compose.yaml` cria uma rede com IPv6, e o `Dockerfile` faz o contêiner preferir o IPv6.
- Uploads duplicados na fonte (18434-t, 18438 (1)) com o mesmo SHA-256: guardo um e registro o descarte.

## Como sei que não faltou nenhuma edição

- 5 camadas cobrem, cada uma, um ponto cego da outra:
1) Reconciliação: todo item listado tem destino (coletado, duplicata, fora do intervalo ou falha), e não há falhas.
2) Sequência sem buraco nas edições normais: Macapá 5385→5423 (39), Fortaleza 18408→18446 (39).
3) Pontas: o 1º número é a última edição antes do intervalo + 1 (do mês de folga). Coletar no sábado protegeu a ponta final.
4) Fortaleza: inventário por mês = totalItems da API.
5) Registros: data e número batem com o nome do arquivo; tipo válido; sem duplicatas; texto legível.

Para provar que a verificação funciona, quebrei os dados de 6 jeitos (edição apagada, duplicada, tipo inválido, texto vazio...): cada quebra foi pega, e o teste achou 2 bugs no próprio verificador.

## O que ficou de fora e o que eu faria com mais tempo 

- Verificação por data e número pela capa(OCR)
- Corrigir automaticamente datas erradas da listagem de Macapá (a verificação acusa mas a decisão é manual)
- Escalar para possíveis fontes diferentes.
- Em intervalos passados, uma "-A" enviada com mais de um mês de atraso pode ficar de fora. Correção: folga até o mês atual.

## O que quebraria primeiro se a fonte mudasse

- Macapá: uma atualização do Livewire (formato do snapshot, nomes changeYear/setMonth) ou do padrão do título, a listagem quebra.
- Fortaleza: mudança na API (/api/search), captcha passando a ser exigido ou mudando o intervalo entre as buscas(o coletor para; não contorna), perda do IPv6 da fonte.

## A parte mais frágil do código

- O OCR de Macapá com a métrica de legibilidade (proporção de palavras comuns): ela mede prosa, não tabela (lixo de OCR chega a 0,11; tabela legítima, 0,07).
- Edição 5420 pg 6(deitada) passou como "legível" com 86 caracteres, corrigido com tamanho mínimo.

## Como usei IA

- Gerou: roteiro de investigação, trechos curtos do coletor e do verificador (eu digitei e adaptei cada um).
- Investiguei as fontes no DevTools: total falso e filtro exclusivo de Macapá, duplicatas e suplementos de Fortaleza, páginas deitadas.
- Corrigi: hipótese "45 resultados = extras" (o total era falso); "primeiro/último" invertidos; a 1ª regra de avisos gerava centenas de falsos positivos.
- Recusei: limite de páginas no while (mantive simples); folga até o mês atual (documentada).
- Cortei: e-mail de dúvidas (resolvidas pela investigação);
