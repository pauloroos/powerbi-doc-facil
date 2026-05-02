import os
import re
import pandas as pd
from graphviz import Digraph

from core.helpers import ensure_embedded_dependency_paths

# Se existir uma cópia portátil do Graphviz embutida no aplicativo,
# adiciona a pasta ao PATH para que o python-graphviz encontre o dot.exe.
try:
    ensure_embedded_dependency_paths()
except Exception:
    # Se a pasta portátil não existir, mantemos o comportamento padrão.
    pass

def extrair_tabela_coluna(texto):
    if texto is None:
        return (None, None)
    try:
        if pd.isna(texto):
            return (None, None)
    except (TypeError, ValueError):
        pass
    texto = str(texto).strip()
    if not texto:
        return (None, None)
    match = re.match(r"'?([^']+)'?\[([^\]]+)]", texto)
    return match.groups() if match else (None, None)

def graph_bool(value):
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    text = str(value).strip().lower()
    return text in {"true", "1", "yes", "sim"}

def gerar_diagrama(path_csv, nome_base, pasta_documentacao):
    df = pd.read_csv(path_csv, sep=';').fillna("")
    os.makedirs(pasta_documentacao, exist_ok=True)
    caminho_imagem = os.path.join(pasta_documentacao, f"{nome_base} - DIAGRAMA.png")

    def gerar_diagrama_vazio():
        dot = Digraph(comment=f"Modelo - {nome_base}", format="png")
        dot.attr(rankdir='TB', nodesep='0.3', ranksep='1.0')
        dot.attr('node', shape='box', style='filled,bold', fontname='Arial', fontsize='12')
        dot.node(nome_base, label=f"{nome_base}\nSem relacionamentos detectados", fillcolor='lightyellow')
        dot.render(caminho_imagem.replace(".png", ""), cleanup=True)
        return caminho_imagem

    if df.empty or "from" not in df.columns or "to" not in df.columns:
        return gerar_diagrama_vazio()

    valid_rows = []
    for _, row in df.iterrows():
        t1, c1 = extrair_tabela_coluna(row["from"])
        t2, c2 = extrair_tabela_coluna(row["to"])
        if t1 and c1 and t2 and c2:
            valid_rows.append(row)

    if not valid_rows:
        return gerar_diagrama_vazio()

    df = pd.DataFrame(valid_rows).reset_index(drop=True)
    df['tabela_destino'] = df['to'].apply(lambda x: extrair_tabela_coluna(x)[0])

    todas_tabelas = pd.concat([
        df['from'].apply(lambda x: extrair_tabela_coluna(x)[0]),
        df['to'].apply(lambda x: extrair_tabela_coluna(x)[0])
    ])
    tabela_central = todas_tabelas.value_counts().idxmax()

    from collections import defaultdict, deque

    grafo_conexo = defaultdict(set)
    for _, row in df.iterrows():
        t1, _ = extrair_tabela_coluna(row['from'])
        t2, _ = extrair_tabela_coluna(row['to'])
        grafo_conexo[t1].add(t2)
        grafo_conexo[t2].add(t1)

    conectadas = set()
    fila = deque([tabela_central])
    while fila:
        atual = fila.popleft()
        if atual not in conectadas:
            conectadas.add(atual)
            fila.extend(grafo_conexo[atual] - conectadas)

    dot = Digraph(comment=f"Snowflake - {nome_base}", format="png")
    dot.attr(rankdir='TB', nodesep='0.3', ranksep='2.0')
    dot.attr('node', shape='box', style='filled,bold', fontname='Arial', fontsize='12')

    dot.node("Legenda", label="""<
        <TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="4" WIDTH="220" BGCOLOR="white">
            <TR><TD><B>Legenda de Relacionamentos</B></TD></TR>
            <TR><TD>→  Filtro da tabela de origem (from) para a tabela de destino (to)</TD></TR>
            <TR><TD>↔️  Filtro bidirecional (ambas direções)</TD></TR>
            <TR><TD><B>1</B>   Um</TD></TR>
            <TR><TD><B>*</B>   Muitos</TD></TR>
        </TABLE>
    >""", shape="plaintext")

    for tabela in conectadas:
        cor = 'gold' if tabela == tabela_central else 'lightyellow'
        dot.node(tabela, fillcolor=cor)

    for _, row in df.iterrows():
        t1, c1 = extrair_tabela_coluna(row['from'])
        t2, c2 = extrair_tabela_coluna(row['to'])
        if t1 in conectadas and t2 in conectadas:
            direcao_simbolo = "↔️" if graph_bool(row["isBidirectional"]) else "→"
            cardinalidade = f"{row['fromCardinality']} {direcao_simbolo} {row['toCardinality']}"
            label = f"""<
                <TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="4" WIDTH="100" BGCOLOR="white">
                    <TR>
                        <TD WIDTH="100"><FONT POINT-SIZE="9">{t1}</FONT><BR/><FONT POINT-SIZE="11"><B>{c1}</B></FONT></TD>
                    </TR>
                    <TR>
                        <TD WIDTH="100"><B>{cardinalidade}</B></TD>
                    </TR>
                    <TR>
                        <TD WIDTH="100"><FONT POINT-SIZE="9">{t2}</FONT><BR/><FONT POINT-SIZE="11"><B>{c2}</B></FONT></TD>
                    </TR>
                </TABLE>
            >"""
            style = "bold" if graph_bool(row["isActive"]) else "dashed"
            dir_type = "both" if graph_bool(row["isBidirectional"]) else "forward"
            dot.edge(t1, t2, label=label, style=style, dir=dir_type)

    dot.render(caminho_imagem.replace(".png", ""), cleanup=True)

    return caminho_imagem
