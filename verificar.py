import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from coletar import LIMITE_LEGIVEL, legibilidade, TAMANHO_MINIMO

PASTA = Path("dados")

def ler_jsonl(caminho):
    with open(caminho, encoding="utf-8") as arquivo:
        return [json.loads(linha) for linha in arquivo]


def camada_reconciliacao(edicoes, inventario, erros):
    urls_dados = {e["url"] for e in edicoes}
    urls_coletadas = {i["url"] for i in inventario if i ["destino"] == "coletado"}
    for item in inventario:
        if item ["destino"] is None:
            erros.append(f"item sem destino: {item['url']}")
        if item["destino"] == "falha":
            erros.append(f"falha na coleta: {item['url']} ({item.get('motivo')})")
        for url in urls_coletadas - urls_dados:
            erros.append(f"inventário diz 'coletado, mas não está nos dados: {url}")
        for url in urls_dados - urls_coletadas:
            erros.append(f"está nos dados, mas não aparece como 'coletado' no inventário: {url}")


def numeros_normais(registros, fonte):
    return sorted(int(r["numero"]) for r in registros
                  if r["fonte"] == fonte and r["tipo"] == "normal")


def camada_sequencia(edicoes, erros):
    for fonte in ("fortaleza", "macapa"):
        numeros = numeros_normais(edicoes, fonte)
        if not numeros:
            erros.append(f"{fonte}: nenhuma edição normal coletada")
            continue
        faltando = sorted(set(range(numeros[0], numeros[-1] + 1)) - set(numeros))
        if faltando:
            erros.append(f"{fonte}: números faltando na sequência: {faltando}")


def camada_pontas(edicoes, inventario, inicio, fim, erros, avisos):
    for fonte in ("fortaleza", "macapa"):
        numeros = numeros_normais(edicoes, fonte)
        antes = [int(i["numero"]) for i in inventario
                 if i ["fonte"] == fonte and i["tipo"] == "normal" and i["data_publicacao"] < inicio]
        if not antes:
            avisos.append(f"{fonte}: nenhuma edição antes do intervalo para conferir a ponta inicial ")
        elif numeros and numeros[0] != max(antes) + 1:
            erros.append(f"{fonte}: ponta inicial: esperado {max(antes) + 1}, primeiro coletado {numeros[0]}")

        ultimo_util = date.fromisoformat(fim)
        while ultimo_util.weekday() >= 5:
            ultimo_util -= timedelta(days=1)
        if not any(e["fonte"] == fonte and e["data_publicacao"] == ultimo_util.isoformat() for e in edicoes):
            avisos.append(f"{fonte}: nenhuma edição no último dia útil ({ultimo_util}); "
                          f"pode ter sido publicada depois da coleta")


def camada_totais(inventario, coleta, erros):
    for mes, total in coleta["totais_fonte"]["fortaleza"].items():
        listados = sum(1 for i in inventario
                       if i["fonte"] == "fortaleza" and i["data_publicacao"][:7] == mes)
        if listados != total:
            erros.append(f"fortaleza {mes}: a API informou {total} itens, o inventário tem {listados}")


def camada_registros(edicoes, inicio, fim, erros, avisos):
    vistos = {}
    for e in edicoes:
        rotulo = f"{e['fonte']} {e['numero']}"
        if e["tipo"] not in ("normal", "extra", "suplemento"):
            erros.append(f"{rotulo}: tipo desconhecido em '{e[titulo_fonte]}'")
        if not inicio <= e["data_publicacao"] <= fim:
            erros.append(f"{rotulo}: data {e['data_publicacao']} fora do intervalo")
        if datetime.fromisoformat(e["coletado_em"]).tzinfo is None:
            erros.append(f"{rotulo}: coletado_em sem fuso horário")

        ano, mes, dia = e["data_publicacao"].split("-")
        if e["fonte"] == "fortaleza":
            confere = f"{dia}{mes}{ano} - {e['numero']}" in e["titulo_fonte"]
        else:
            confere = f"-{e['numero']}-" in e["url"] and f"{dia}.{mes}.{ano}" in e["url"]
        if not confere:
            erros.append(f"{rotulo}: data ou número não batem com o nome do arquivo ({e['url']})")

        chave = (e["fonte"], e["numero"], e["tipo"])
        if chave in vistos:
            if vistos[chave] == e["sha256"]:
                erros.append(f"{rotulo}: duplicata não removida (mesmo hash)")
            else:
                avisos.append(f"{rotulo}: duas versões com conteúdo diferente (possível retificação)")
        vistos[chave] = e["sha256"]


NOTA_MINIMA_PAGINA = 0.05  # abaixo da tabela legítima mais pobre medida (0,07); pega o lixo grosseiro (0,04)

def pagina_suspeita(texto):
    return len(texto.strip()) < TAMANHO_MINIMO or legibilidade(texto) < NOTA_MINIMA_PAGINA


def camada_texto(edicoes, erros, avisos):
    for e in edicoes:
        rotulo = f"{e['fonte']} {e['numero']}"
        paginas = e["texto"].split("\f")
        if len(paginas) != e["paginas"]:
            erros.append(f"{rotulo}: o texto tem {len(paginas)} páginas, o PDF tem {e['paginas']}")
        nota = legibilidade(e["texto"])
        if nota < LIMITE_LEGIVEL:
            erros.append(f"{rotulo}: documento ilegível (nota {nota: .2f})")
        revisar = [n + 1 for n, p in enumerate(paginas) if pagina_suspeita(p)]
        if revisar:
            avisos.append(f"{rotulo}: páginas para revisão manual: {revisar}")


def main():
    edicoes = ler_jsonl(PASTA / "edicoes.jsonl")
    inventario = ler_jsonl(PASTA / "inventario.jsonl")
    coleta = json.loads((PASTA / "coleta.json").read_text(encoding="utf-8"))
    erros, avisos = [], []

    camada_reconciliacao(edicoes, inventario, erros)
    camada_sequencia(edicoes, erros)
    camada_pontas(edicoes, inventario, coleta["inicio"], coleta["fim"], erros, avisos)
    camada_totais(inventario, coleta, erros)
    camada_registros(edicoes, coleta["inicio"], coleta["fim"], erros, avisos)
    camada_texto(edicoes, erros, avisos)

    for aviso in avisos:
        print("AVISO:", aviso)
    for erro in erros:
        print("ERRO:", erro)
    print(f"{len(edicoes)} edições verificadas: {len(erros)} erros, {len(avisos)} avisos")
    sys.exit(1 if erros else 0)


if __name__ == "__main__":
    main()